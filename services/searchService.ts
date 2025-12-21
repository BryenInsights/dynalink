import { VectorData, SearchResult } from '../types';
import { generateEmbeddings } from './geminiService';

// Standard stop words to reduce noise in keyword matching
const STOP_WORDS = new Set([
  'the', 'and', 'for', 'with', 'was', 'are', 'this', 'that', 'but', 
  'from', 'not', 'have', 'has', 'had', 'what', 'when', 'where', 'who', 
  'why', 'how', 'is', 'it', 'in', 'on', 'to', 'of', 'a', 'an', 'my', 'i', 'you'
]);

// Cosine Similarity
const cosineSimilarity = (vecA: number[], vecB: number[]): number => {
  if (!vecA || !vecB || vecA.length !== vecB.length) {
    console.warn(`[CosineSim] Invalid vectors: vecA=${vecA?.length}, vecB=${vecB?.length}`);
    return 0;
  }
  
  let dotProduct = 0;
  let normA = 0;
  let normB = 0;
  for (let i = 0; i < vecA.length; i++) {
    dotProduct += vecA[i] * vecB[i];
    normA += vecA[i] * vecA[i];
    normB += vecB[i] * vecB[i];
  }
  
  if (normA === 0 || normB === 0) {
    console.warn(`[CosineSim] Zero-magnitude vector detected. normA=${normA}, normB=${normB}`);
    return 0;
  }
  
  return dotProduct / (Math.sqrt(normA) * Math.sqrt(normB));
};

// Keyword Score (Filtered BM25 approximation)
const keywordScore = (query: string, text: string): { score: number, matches: string[] } => {
  // Normalize and split query into significant terms
  const queryTerms = query.toLowerCase()
    .replace(/[^\w\s]/g, '') // Remove punctuation
    .split(/\s+/)
    .filter(t => t.length > 1 && !STOP_WORDS.has(t)); // Filter single chars and stop words
  
  if (queryTerms.length === 0) return { score: 0, matches: [] };

  const textLower = text.toLowerCase();
  let matches: string[] = [];
  
  // Check for presence of each term
  queryTerms.forEach(term => {
    if (textLower.includes(term)) matches.push(term);
  });
  
  // Score is percentage of query terms found
  const uniqueMatches = new Set(matches);
  const score = Math.min(uniqueMatches.size / queryTerms.length, 1);
  
  return { score, matches: Array.from(uniqueMatches) };
};

export const hybridSearch = async (
  query: string,
  vectorStore: VectorData[],
  topK: number = 5,
  semanticWeight: number = 0.7,
  keywordWeight: number = 0.3,
  minScore: number = 0.0
): Promise<SearchResult[]> => {
  
  console.log(`[HybridSearch] Starting search for query: "${query.substring(0, 50)}..."`);
  console.log(`[HybridSearch] Vector store size: ${vectorStore.length} items`);
  console.log(`[HybridSearch] Weights - Semantic: ${semanticWeight}, Keyword: ${keywordWeight}`);
  
  // Validate inputs
  if (!query || query.trim().length === 0) {
    throw new Error("Query cannot be empty");
  }
  
  if (!vectorStore || vectorStore.length === 0) {
    throw new Error("Vector store is empty");
  }
  
  // Validate that vectorStore items have embeddings
  const itemsWithEmbeddings = vectorStore.filter(item => 
    item.embedding && Array.isArray(item.embedding) && item.embedding.length > 0
  );
  
  if (itemsWithEmbeddings.length === 0 && semanticWeight > 0) {
    console.warn(`[HybridSearch] No items with embeddings found in vector store. Falling back to keyword-only search.`);
    semanticWeight = 0;
    keywordWeight = 1.0;
  } else if (itemsWithEmbeddings.length < vectorStore.length) {
    console.warn(`[HybridSearch] Only ${itemsWithEmbeddings.length}/${vectorStore.length} items have embeddings.`);
  }
  
  // 1. Get Query Embedding
  let queryEmbedding: number[] | null = null;
  let embedGenerationFailed = false;
  
  if (semanticWeight > 0) {
    try {
      console.log(`[HybridSearch] Generating query embedding...`);
      const embeddings = await generateEmbeddings([query], 'RETRIEVAL_QUERY');
      queryEmbedding = embeddings[0];
      
      // CRITICAL: Check if embedding is valid (not all zeros)
      const isZeroVector = queryEmbedding.every(v => v === 0);
      const hasNaN = queryEmbedding.some(v => isNaN(v));
      
      if (isZeroVector) {
        console.error(`[HybridSearch] Query embedding is zero-vector! This indicates embedding generation failed silently.`);
        embedGenerationFailed = true;
      } else if (hasNaN) {
        console.error(`[HybridSearch] Query embedding contains NaN values!`);
        embedGenerationFailed = true;
      } else {
        // Calculate magnitude to verify it's a real embedding
        const magnitude = Math.sqrt(queryEmbedding.reduce((sum, v) => sum + v * v, 0));
        console.log(`[HybridSearch] Query embedding generated successfully. Magnitude: ${magnitude.toFixed(4)}`);
        
        if (magnitude < 0.001) {
          console.warn(`[HybridSearch] Query embedding has suspiciously low magnitude: ${magnitude}`);
          embedGenerationFailed = true;
        }
      }
      
    } catch (error) {
      console.error(`[HybridSearch] Failed to generate query embedding:`, error);
      embedGenerationFailed = true;
    }
    
    // Fall back to keyword-only if embedding failed
    if (embedGenerationFailed) {
      console.warn(`[HybridSearch] Falling back to keyword-only search due to embedding failure.`);
      queryEmbedding = null;
      semanticWeight = 0;
      keywordWeight = 1.0;
    }
  }
  
  // 2. Score Items
  console.log(`[HybridSearch] Scoring ${vectorStore.length} items...`);
  
  const scoredResults = vectorStore.map((item, idx) => {
    let semScore = 0;
    
    // Only compute semantic score if we have valid embeddings
    if (queryEmbedding && item.embedding && Array.isArray(item.embedding) && item.embedding.length > 0) {
      // Additional validation: check item embedding is not zero-vector
      const itemIsZeroVector = item.embedding.every(v => v === 0);
      if (itemIsZeroVector) {
        if (idx < 3) { // Only log first 3 to avoid spam
          console.warn(`[HybridSearch] Item ${item.id} has zero-vector embedding. Semantic score will be 0.`);
        }
        semScore = 0;
      } else {
        semScore = cosineSimilarity(queryEmbedding, item.embedding);
      }
    }
    
    const { score: kwScore, matches } = keywordScore(query, item.content);
    
    // Weighted Combination
    const finalScore = (semScore * semanticWeight) + (kwScore * keywordWeight);
    
    return {
      nodeId: item.id,
      score: finalScore,
      content: item.content,
      breakdown: {
        semantic: semScore,
        keyword: kwScore,
        semanticWeighted: semScore * semanticWeight,
        keywordWeighted: kwScore * keywordWeight
      },
      matches
    };
  });

  // 3. Filter, Sort and Slice
  const filteredResults = scoredResults
    .filter(res => res.score >= minScore)
    .sort((a, b) => b.score - a.score)
    .slice(0, topK);
  
  console.log(`[HybridSearch] Found ${filteredResults.length} results above minScore ${minScore}`);
  
  if (filteredResults.length > 0) {
    console.log(`[HybridSearch] Top result score: ${filteredResults[0].score.toFixed(4)} ` +
                `(sem: ${filteredResults[0].breakdown.semantic.toFixed(4)}, ` +
                `kw: ${filteredResults[0].breakdown.keyword.toFixed(4)})`);
  } else {
    console.warn(`[HybridSearch] No results found! Consider lowering minScore or checking your data.`);
  }
  
  return filteredResults;
};