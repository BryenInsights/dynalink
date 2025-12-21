import * as d3 from 'd3';

export enum NodeType {
  DOCUMENT = 'document',
  SECTION = 'section',
  CHUNK = 'chunk'
}

export interface GraphNode extends d3.SimulationNodeDatum {
  id: string;
  type: NodeType;
  content: string;
  label: string;
  parentId?: string;
  level: number;
}

export interface GraphLink extends d3.SimulationLinkDatum<GraphNode> {
  source: string | GraphNode;
  target: string | GraphNode;
  value: number;
  type?: 'parent' | 'sibling' | 'semantic';
}

export interface KnowledgeGraph {
  nodes: GraphNode[];
  links: GraphLink[];
}

export interface VectorData {
  id: string;
  embedding: number[];
  content: string;
  nodeType: NodeType;
}

export interface ProcessingState {
  status: 'idle' | 'parsing' | 'structuring' | 'chunking' | 'embedding' | 'complete' | 'error';
  message: string;
  progress: number;
  currentStep?: number; // 0-4 for pipeline
}

export interface SearchResult {
  nodeId: string;
  score: number;
  content: string;
  breakdown: {
    semantic: number;
    keyword: number;
    semanticWeighted: number;
    keywordWeighted: number;
  };
  matches: string[];
}

export type SearchPhase = 'idle' | 'semantic' | 'keyword' | 'hybrid';

export type ResultScores = Record<string, {
  semantic: number;
  keyword: number;
  hybrid: number;
}>;

export interface LogEntry {
  timestamp: string;
  message: string;
  type: 'info' | 'metric' | 'success' | 'warning';
}

export type Logger = (message: string, type?: 'info' | 'metric' | 'success' | 'warning') => void;

export interface AppMetrics {
  pdfPages: number;
  totalTokens: number;
  totalChunks: number;
  graphDensity: number;
  lastQueryTime: number;
  chunksUsed: number;
}