import { GoogleGenAI, Type } from "@google/genai";
import { GraphNode, GraphLink, NodeType, VectorData, Logger } from '../types';

// Initialize Gemini Client
const getClient = () => {
  const apiKey = process.env.API_KEY || (typeof window !== 'undefined' && (window as any).process?.env?.API_KEY);
  if (!apiKey) throw new Error("API Key not found");
  return new GoogleGenAI({ apiKey });
};

// 1. Structure Analysis (Chunked)
export const analyzeDocumentStructure = async (
  fullText: string,
  onProgress?: (percent: number, message: string) => void,
  logger?: Logger
): Promise<{ title: string; sections: { title: string; content: string }[] }> => {
  const ai = getClient();
  
  // Use chunks to allow for progress reporting and handling large docs
  // 40,000 chars is roughly 10k tokens, well within Flash limits but allows granular updates
  const CHUNK_SIZE = 40000; 
  const totalLength = fullText.length;
  
  if (logger) logger(`Initializing Gemini 1.5 Flash for structure analysis. Split strategy: ${CHUNK_SIZE} chars/batch.`, 'info');

  const chunks: string[] = [];
  for (let i = 0; i < totalLength; i += CHUNK_SIZE) {
    chunks.push(fullText.slice(i, i + CHUNK_SIZE));
  }
  
  const totalChunks = chunks.length;
  let documentTitle = "Uploaded Document";
  let allSections: { title: string; content: string }[] = [];

  for (let i = 0; i < totalChunks; i++) {
    const chunkText = chunks[i];
    const isFirstChunk = i === 0;
    
    // Report detailed progress
    if (onProgress) {
      const percent = Math.round(((i) / totalChunks) * 100);
      onProgress(percent, `Analyzing content part ${i + 1} of ${totalChunks}...`);
    }

    if (logger) logger(`Processing Analysis Chunk ${i+1}/${totalChunks} (${chunkText.length} chars). Requesting JSON Schema...`, 'info');

    const prompt = `
      Analyze the following text fragment from a document (Part ${i+1} of ${totalChunks}).
      ${isFirstChunk ? "1. Identify the main title of the document." : ""}
      ${isFirstChunk ? "2" : "1"}. Divide the content into logical major sections found IN THIS TEXT FRAGMENT.
      
      Rules:
      - Return a JSON object with 'sections' (list of { title: string, content: string }).
      - Important: Preserve the original text content in the 'content' field of sections.
      - If no distinct headers are found, treat the text as a single section titled "General Content".
      ${isFirstChunk ? "- Include 'title' field for the document title." : ""}
    `;

    let chunkSections: { title: string; content: string }[] = [];
    let processingSuccess = false;

    try {
      const response = await ai.models.generateContent({
        model: 'gemini-3-flash-preview',
        contents: prompt + `\n\nText Fragment:\n${chunkText}`,
        config: {
          responseMimeType: "application/json",
          responseSchema: {
            type: Type.OBJECT,
            properties: {
              ...(isFirstChunk ? { title: { type: Type.STRING } } : {}),
              sections: {
                type: Type.ARRAY,
                items: {
                  type: Type.OBJECT,
                  properties: {
                    title: { type: Type.STRING },
                    content: { type: Type.STRING }
                  }
                }
              }
            }
          }
        }
      });

      const result = JSON.parse(response.text || "{}");
      
      if (isFirstChunk && result.title) {
        documentTitle = result.title;
        if (logger) logger(`Identified Document Title: "${documentTitle}"`, 'success');
      }
      
      if (result.sections && Array.isArray(result.sections) && result.sections.length > 0) {
        chunkSections = result.sections;
        processingSuccess = true;
        if (logger) logger(`Chunk ${i+1}: Identified ${result.sections.length} sections.`, 'metric');
      }
    } catch (e) {
      console.error(`Chunk ${i + 1} analysis failed`, e);
      if (logger) logger(`Analysis Error on chunk ${i+1}: ${e instanceof Error ? e.message : String(e)}`, 'warning');
    }

    // FALLBACK: If API failed or returned empty sections, use raw text
    if (!processingSuccess || chunkSections.length === 0) {
        if (logger) logger(`Chunk ${i+1}: Structure analysis yielded no sections. Fallback to raw text.`, 'warning');
        chunkSections = [{ 
            title: `Part ${i+1} Content`, 
            content: chunkText 
        }];
    }

    allSections = [...allSections, ...chunkSections];
  }

  if (logger) logger(`Structure Analysis Complete. Total Sections: ${allSections.length}`, 'success');

  return {
    title: documentTitle,
    sections: allSections
  };
};

// 2. Embedding Generation (Using SDK) - FIXED VERSION
export const generateEmbeddings = async (
  texts: string[], 
  taskType: 'RETRIEVAL_DOCUMENT' | 'RETRIEVAL_QUERY' = 'RETRIEVAL_DOCUMENT',
  logger?: Logger
): Promise<number[][]> => {
  const ai = getClient();
  
  // Filter out empty strings FIRST and reject them immediately
  const processedTexts = texts.map((text, index) => ({
    text: text.trim(),
    originalIndex: index
  }));
  
  const validEntries = processedTexts.filter(entry => entry.text.length > 0);
  const emptyCount = texts.length - validEntries.length;
  
  // CRITICAL: If there are empty texts, FAIL instead of filling with zeros
  if (emptyCount > 0) {
    const emptyIndices = processedTexts
      .filter(entry => entry.text.length === 0)
      .map(entry => entry.originalIndex);
    
    const errorMsg = `Cannot generate embeddings: ${emptyCount} empty text(s) at indices: ${emptyIndices.join(', ')}. Empty texts must be filtered before calling generateEmbeddings.`;
    
    if (logger) logger(errorMsg, 'warning');
    throw new Error(errorMsg);
  }
  
  // Now we know all entries are valid - create result array
  const finalEmbeddings: number[][] = [];
  
  const BATCH_SIZE = 5; 
  
  if (logger) logger(`Starting Embeddings (${taskType}). Model: text-embedding-004. Total items: ${validEntries.length}.`, 'info');
  
  for (let i = 0; i < validEntries.length; i += BATCH_SIZE) {
    const batch = validEntries.slice(i, i + BATCH_SIZE);
    const batchNum = Math.floor(i / BATCH_SIZE) + 1;
    const totalBatches = Math.ceil(validEntries.length / BATCH_SIZE);
    
    try {
      if (logger) logger(`Embedding Batch ${batchNum}/${totalBatches}...`, 'info');

      // Execute in parallel within the batch using SDK
      const promises = batch.map(async (entry) => {
        try {
          const response = await ai.models.embedContent({
            model: 'text-embedding-004',
            contents: entry.text,
            config: {
              taskType: taskType,
            }
          });

          // FIXED: The @google/genai SDK returns embeddings as an array
          // For single content input, access first embedding's values
          if (!response.embeddings || !response.embeddings[0]?.values) {
              // Detailed Debug Logging
              console.error(`[Gemini Debug] Embed response missing values for batch item.`);
              console.error(`[Gemini Debug] Response structure:`, JSON.stringify(response, null, 2));
              throw new Error(`API returned invalid embedding structure. Expected response.embeddings[0].values`);
          }

          const values = response.embeddings[0].values;
          
          // Validate embedding dimension
          if (!Array.isArray(values) || values.length === 0) {
              throw new Error(`Invalid embedding values: expected non-empty array, got ${typeof values}`);
          }

          return values; // Just return the values directly
        } catch (err: any) {
          console.error(`[Gemini] Embedding failed:`, err.message);
          console.error(`[Gemini] Text preview:`, entry.text.substring(0, 100));
          throw err; // Re-throw to fail fast instead of silent failure
        }
      });

      const results = await Promise.all(promises);

      // Add all embeddings to final array
      finalEmbeddings.push(...results);
      
      if (logger) logger(`Batch ${batchNum} complete. ${results.length}/${batch.length} succeeded.`, 'metric');

    } catch (e: any) {
      console.error("Embedding batch failed", e);
      if (logger) logger(`Embedding Batch ${batchNum} Failed: ${e.message}`, 'warning');
      throw e; // Fail fast - don't continue with broken embeddings
    }
    
    // Small delay to prevent rate limiting
    await new Promise(resolve => setTimeout(resolve, 200));
  }
  
  if (logger) logger(`Embedding Generation Complete.`, 'success');
  return finalEmbeddings;
};

// 3. Answer Generation
export const generateAnswer = async (query: string, contextChunks: string[]): Promise<{ answer: string; citations: number[] }> => {
  const ai = getClient();
  
  const contextString = contextChunks.map((chunk, idx) => `[Excerpt ${idx + 1}]: ${chunk}`).join("\n\n");
  
  const prompt = `
    You are a helpful expert assistant. 
    Based ONLY on the following relevant excerpts from a document, answer the user's question.
    
    Rules:
    1. Provide a clear, synthesized answer.
    2. Cite which excerpts you used by referring to them as [Excerpt X].
    3. If the provided excerpts do not contain the answer, state "The relevant information is not found in the retrieved excerpts."
    
    User Question: ${query}
    
    Relevant Excerpts:
    ${contextString}
    
    Answer:
  `;

  try {
    const response = await ai.models.generateContent({
      model: 'gemini-3-flash-preview',
      contents: prompt
    });
    
    return {
      answer: response.text || "Could not generate an answer.",
      citations: [] 
    };
  } catch (e) {
    console.error("Answer generation failed", e);
    return { answer: "Error generating answer from Gemini.", citations: [] };
  }
};