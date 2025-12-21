import { GraphNode, GraphLink, NodeType, VectorData, Logger } from '../types';
import { generateEmbeddings } from './geminiService';

// Helper to split text into chunks (approx 300-500 chars/tokens)
const chunkText = (text: string, maxChars = 800): string[] => {
  const sentences = text.match(/[^.!?]+[.!?]+/g) || [text];
  const chunks: string[] = [];
  let currentChunk = '';

  for (const sentence of sentences) {
    if ((currentChunk + sentence).length > maxChars) {
      chunks.push(currentChunk.trim());
      currentChunk = sentence;
    } else {
      currentChunk += ' ' + sentence;
    }
  }
  if (currentChunk.trim()) chunks.push(currentChunk.trim());
  return chunks;
};

export const buildKnowledgeGraph = async (
  docTitle: string, 
  sections: { title: string; content: string }[],
  updateProgress: (msg: string, val: number) => void,
  logger?: Logger
): Promise<{ nodes: GraphNode[]; links: GraphLink[]; vectorStore: VectorData[] }> => {
  
  const nodes: GraphNode[] = [];
  const links: GraphLink[] = [];
  const vectorStore: VectorData[] = [];

  if (logger) logger(`Building Graph Structure. Root: "${docTitle}"`, 'info');

  // 1. Root Node
  const rootId = 'root';
  nodes.push({
    id: rootId,
    type: NodeType.DOCUMENT,
    label: docTitle,
    content: docTitle,
    level: 0
  });

  updateProgress("Processing sections...", 20);

  let totalChunks = 0;
  const tempChunks: { id: string; content: string; parentId: string }[] = [];

  // 2. Process Sections & Chunks
  sections.forEach((section, idx) => {
    const sectionId = `sec-${idx}`;
    
    // Add Section Node
    nodes.push({
      id: sectionId,
      type: NodeType.SECTION,
      label: section.title,
      content: section.title, // Section nodes hold title as content
      parentId: rootId,
      level: 1
    });

    // Link Document -> Section
    links.push({
      source: rootId,
      target: sectionId,
      value: 2 // Strength
    });

    // Create Chunks
    const chunks = chunkText(section.content);
    
    if (logger && idx < 3) {
        // Log details for the first few sections so user sees what's happening without spam
        logger(`Section "${section.title.substring(0, 20)}..." split into ${chunks.length} semantic chunks.`, 'info');
    }

    chunks.forEach((chunkContent, cIdx) => {
      const chunkId = `chk-${idx}-${cIdx}`;
      totalChunks++;
      
      nodes.push({
        id: chunkId,
        type: NodeType.CHUNK,
        label: `Excerpt ${cIdx + 1}`,
        content: chunkContent,
        parentId: sectionId,
        level: 2
      });

      links.push({
        source: sectionId,
        target: chunkId,
        value: 1
      });

      tempChunks.push({ id: chunkId, content: chunkContent, parentId: sectionId });
    });
  });

  if (logger) logger(`Graph Topology: ${nodes.length} Nodes, ${links.length} Links. Total Chunks: ${totalChunks}`, 'metric');
  
  // ARTIFICIAL DELAY: Allow the UI to show the "Chunking" state before jumping to Embeddings
  updateProgress(`Created ${totalChunks} logical chunks. preparing embeddings...`, 50);
  await new Promise(resolve => setTimeout(resolve, 800));

  // 3. Generate Embeddings for Chunks (for search)
  // CRITICAL: Filter out any empty chunks before embedding
  const validChunks = tempChunks.filter(c => c.content.trim().length > 0);
  
  if (validChunks.length < tempChunks.length) {
    const emptyCount = tempChunks.length - validChunks.length;
    if (logger) logger(`Warning: Filtered out ${emptyCount} empty chunks before embedding.`, 'warning');
  }
  
  if (validChunks.length > 0) {
    const chunkContents = validChunks.map(c => c.content);
    
    // Pass logger to embedding service
    // Use 'RETRIEVAL_DOCUMENT' task type
    const embeddings = await generateEmbeddings(chunkContents, 'RETRIEVAL_DOCUMENT', logger);
    
    // Map embeddings back to chunks
    validChunks.forEach((c, i) => {
      vectorStore.push({
        id: c.id,
        content: c.content,
        nodeType: NodeType.CHUNK,
        embedding: embeddings[i]
      });
    });
    
    if (logger) logger(`Vector Store populated. ${vectorStore.length} vectors indexed (${validChunks.length} valid chunks).`, 'success');
  } else {
    if (logger) logger(`Warning: No valid chunks to embed!`, 'warning');
  }
  updateProgress("Finalizing graph...", 90);

  return { nodes, links, vectorStore };
};