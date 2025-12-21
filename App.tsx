import React, { useState, useEffect, useRef } from 'react';
import PDFUploader from './components/PDFUploader';
import GraphVisualization from './components/GraphVisualization';
import QueryInterface from './components/QueryInterface';
import AnswerDisplay from './components/AnswerDisplay';
import ProcessingPipeline from './components/ProcessingPipeline';
import HybridSearchExplainer from './components/HybridSearchExplainer';
import EducationalSidebar from './components/EducationalSidebar';
import MetricsDashboard from './components/MetricsDashboard';
import Neo4jConfig from './components/Neo4jConfig';

import { extractTextFromPDF } from './services/pdfService';
import { analyzeDocumentStructure, generateAnswer } from './services/geminiService';
import { buildKnowledgeGraph } from './services/graphBuilder';
import { hybridSearch } from './services/searchService';
import { syncGraphToNeo4j } from './services/neo4jService';
import { KnowledgeGraph, ProcessingState, VectorData, NodeType, LogEntry, Logger, AppMetrics, SearchResult, SearchPhase, ResultScores } from './types';

const App: React.FC = () => {
  // Modes
  const [learningMode, setLearningMode] = useState(true);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [neo4jModalOpen, setNeo4jModalOpen] = useState(false);
  const [neo4jConnected, setNeo4jConnected] = useState(false);

  // Data State
  const [graphData, setGraphData] = useState<KnowledgeGraph>({ nodes: [], links: [] });
  const [vectorStore, setVectorStore] = useState<VectorData[]>([]);
  const [metrics, setMetrics] = useState<AppMetrics>({ pdfPages: 0, totalTokens: 0, totalChunks: 0, graphDensity: 0, lastQueryTime: 0, chunksUsed: 0 });
  
  // UI State
  const [processingState, setProcessingState] = useState<ProcessingState>({ status: 'idle', message: '', progress: 0 });
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [highlightedIds, setHighlightedIds] = useState<string[]>([]);
  const [answer, setAnswer] = useState<string | null>(null);
  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
  const [isAnswering, setIsAnswering] = useState(false);
  
  // Visualization State for Search Animation
  const [searchPhase, setSearchPhase] = useState<SearchPhase>('idle');
  const [resultScores, setResultScores] = useState<ResultScores>({});

  // Check for API Key on mount
  useEffect(() => {
    const apiKey = process.env.API_KEY || (typeof window !== 'undefined' && (window as any).process?.env?.API_KEY);
    if (!apiKey) {
      setProcessingState({
         status: 'error', 
         message: 'API Key missing. Set process.env.API_KEY or append ?key=YOUR_API_KEY to the URL.',
         progress: 0
      });
    }
  }, []);

  // Logger helper
  const addLog: Logger = (message, type = 'info') => {
    const now = new Date();
    const timeStr = now.toLocaleTimeString('en-US', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' });
    const ms = now.getMilliseconds().toString().padStart(3, '0');
    const timestamp = `${timeStr}.${ms}`;
    setLogs(prev => [...prev, { timestamp, message, type }]);
  };

  const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

  const handleUpload = async (file: File) => {
    try {
      setLogs([]); 
      addLog(`Initializing pipeline for ${file.name}...`, 'info');

      // 1. PDF Extraction
      setProcessingState({ status: 'parsing', message: 'Extracting PDF...', progress: 5 });
      const text = await extractTextFromPDF(file, (p) => setProcessingState({ status: 'parsing', message: 'Extracting...', progress: 5 + (p * 0.2) }), addLog);
      
      // Update page metrics
      setMetrics(prev => ({ ...prev, pdfPages: Math.ceil(text.length / 3000), totalTokens: Math.ceil(text.length / 4) }));
      
      await sleep(500); // Visual pause

      // 2. Structure Analysis
      setProcessingState({ status: 'structuring', message: 'Analyzing Structure...', progress: 30 });
      const structure = await analyzeDocumentStructure(text, (p, msg) => setProcessingState({ status: 'structuring', message: msg, progress: 30 + (p * 0.3) }), addLog);
      
      await sleep(500); // Visual pause

      // 3. Chunking (Explicit Phase)
      setProcessingState({ status: 'chunking', message: 'Splitting into semantic chunks...', progress: 60 });
      // We perform a visual update here. The actual splitting happens at start of buildKnowledgeGraph
      addLog('Initiating intelligent text chunking...', 'info');
      await sleep(1000); // Allow user to see "Chunking" step active

      // 4. Graph Build & Embeddings
      setProcessingState({ status: 'embedding', message: 'Generating Embeddings...', progress: 70 });
      // buildKnowledgeGraph has an internal pause between topology build and embedding for smoothness
      const { nodes, links, vectorStore: vs } = await buildKnowledgeGraph(structure.title, structure.sections, (msg, val) => {
          setProcessingState(prev => ({ ...prev, message: msg, progress: 70 + (val * 0.25) }));
      }, addLog);
      
      setGraphData({ nodes, links });
      setVectorStore(vs);
      
      // 5. Sync to Neo4j if connected
      if (neo4jConnected) {
         setProcessingState({ status: 'complete', message: 'Syncing to Neo4j...', progress: 95 });
         await syncGraphToNeo4j(nodes, links, addLog);
      }
      
      // Update Metrics
      const density = links.length / (nodes.length * (nodes.length - 1) / 2 || 1);
      setMetrics(prev => ({ ...prev, totalChunks: vs.length, graphDensity: density }));

      setProcessingState({ status: 'complete', message: 'Graph Ready', progress: 100 });
      addLog('Pipeline complete.', 'success');
      
    } catch (error: any) {
      setProcessingState({ status: 'error', message: error.message || 'Error', progress: 0 });
      addLog(`Failure: ${error.message}`, 'warning');
    }
  };

  const handleSearch = async (query: string) => {
    if (!vectorStore.length) return;
    
    setIsAnswering(true);
    setAnswer(null);
    setHighlightedIds([]);
    setSearchResults([]);
    setSearchPhase('idle');
    setResultScores({});
    
    const startTime = performance.now();

    try {
      // 1. Hybrid Search with Smart Fallback
      let results = await hybridSearch(query, vectorStore, 5, 0.7, 0.3, 0.20);
      
      if (results.length === 0) {
        addLog(`Standard search yielded no results. Relaxing constraints...`, 'warning');
        results = await hybridSearch(query, vectorStore, 5, 0.7, 0.3, 0.01);
      }

      setSearchResults(results);
      
      // Map results to scores for graph visualization
      const scoresMap: ResultScores = {};
      results.forEach(r => {
        scoresMap[r.nodeId] = {
          semantic: r.breakdown.semantic,
          keyword: r.breakdown.keyword,
          hybrid: r.score
        };
      });
      setResultScores(scoresMap);

      if (results.length === 0) {
        setAnswer("I couldn't find any information in the document matching your query. Please check the document content or try a different question.");
        setIsAnswering(false);
        return;
      } else {
        addLog(`Search returned ${results.length} chunks. Top score: ${results[0].score.toFixed(3)}`, 'success');
      }

      // --- ANIMATION SEQUENCE START ---
      
      // Phase 1: Semantic
      setSearchPhase('semantic');
      await sleep(1500);

      // Phase 2: Keyword
      setSearchPhase('keyword');
      await sleep(1500);

      // Phase 3: Hybrid
      setSearchPhase('hybrid');
      await sleep(1500);

      // Phase 4: Path Highlighting (Existing Logic)
      setSearchPhase('idle'); // Clear labels
      
      const nodeIdsToHighlight = new Set<string>(['root']);
      const relevantChunks: string[] = [];

      results.forEach(res => {
        const node = graphData.nodes.find(n => n.id === res.nodeId);
        if (node) {
          nodeIdsToHighlight.add(node.id); 
          if (node.parentId) nodeIdsToHighlight.add(node.parentId); 
          relevantChunks.push(res.content);
        }
      });

      // Update Highlight Animation (Sequenced)
      const uniqueIds = Array.from(nodeIdsToHighlight);
      setHighlightedIds(['root']); // Start at root
      
      setTimeout(() => {
         const sections = uniqueIds.filter(id => graphData.nodes.find(n => n.id === id)?.type === NodeType.SECTION);
         setHighlightedIds(prev => [...prev, ...sections]);
      }, 500);

      setTimeout(() => {
         const chunks = uniqueIds.filter(id => graphData.nodes.find(n => n.id === id)?.type === NodeType.CHUNK);
         setHighlightedIds(prev => [...prev, ...chunks]);
      }, 1000);

      // 3. Generate Answer
      const { answer: generatedAnswer } = await generateAnswer(query, relevantChunks);
      setAnswer(generatedAnswer);
      
      // Update Metrics
      const endTime = performance.now();
      setMetrics(prev => ({ 
          ...prev, 
          lastQueryTime: (endTime - startTime) / 1000,
          chunksUsed: relevantChunks.length
      }));

    } catch (error) {
      console.error("Search failed", error);
      setAnswer("Error occurred during search.");
    } finally {
      setIsAnswering(false);
    }
  };

  const isGraphReady = processingState.status === 'complete' && graphData.nodes.length > 0;

  return (
    <div className="flex flex-col h-screen bg-white overflow-hidden font-sans text-slate-900">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 px-6 py-3 flex justify-between items-center z-50 shadow-sm shrink-0 h-16 relative">
        <div className="flex items-center gap-3">
           <div className="flex items-center justify-center">
             <svg className="w-8 h-8 text-[#f0640f]" viewBox="0 0 100 100" fill="none" stroke="currentColor" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round">
                {/* Lines */}
                <line x1="50" y1="50" x2="88" y2="22" strokeWidth="6" />
                <line x1="50" y1="50" x2="12" y2="78" strokeWidth="6" />
                <line x1="50" y1="50" x2="78" y2="82" strokeWidth="6" />
                
                {/* Center */}
                <circle cx="50" cy="50" r="24" stroke="currentColor" fill="white" strokeWidth="8"/>
                <circle cx="50" cy="50" r="12" fill="currentColor" stroke="none" />
                
                {/* Nodes */}
                <circle cx="88" cy="22" r="9" fill="white" stroke="currentColor" strokeWidth="5"/>
                <circle cx="12" cy="78" r="9" fill="white" stroke="currentColor" strokeWidth="5"/>
                <circle cx="78" cy="82" r="7" fill="white" stroke="currentColor" strokeWidth="5"/>
             </svg>
           </div>
           <div>
               <h1 className="text-xl font-bold text-gray-800 tracking-tight leading-none">DynaLink</h1>
               <span className="text-[10px] text-[#f0640f] uppercase tracking-widest font-bold">Educational Workbench</span>
           </div>
        </div>
        
        <div className="flex items-center gap-4">
            <button
                onClick={() => setNeo4jModalOpen(true)}
                className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors border ${
                    neo4jConnected 
                    ? 'bg-indigo-50 border-indigo-200 text-indigo-700 hover:bg-indigo-100' 
                    : 'bg-white border-gray-200 text-gray-600 hover:bg-gray-50'
                }`}
            >
                <div className={`w-2 h-2 rounded-full ${neo4jConnected ? 'bg-indigo-500 animate-pulse' : 'bg-gray-300'}`}></div>
                {neo4jConnected ? 'Neo4j Active' : 'Connect Neo4j'}
            </button>

            <div className="w-px h-6 bg-gray-200"></div>

            <div className="flex items-center bg-gray-100 rounded-full p-1 border border-gray-200 shadow-inner">
                <button 
                    onClick={() => setLearningMode(false)}
                    className={`px-4 py-1.5 rounded-full text-xs font-semibold transition-all duration-200 ${!learningMode ? 'bg-white shadow text-gray-900' : 'text-gray-500 hover:text-gray-700'}`}
                >
                    Tool Mode
                </button>
                <button 
                    onClick={() => { setLearningMode(true); setSidebarOpen(true); }}
                    className={`px-4 py-1.5 rounded-full text-xs font-semibold transition-all duration-200 flex items-center gap-1.5 ${learningMode ? 'bg-indigo-600 shadow text-white' : 'text-gray-500 hover:text-gray-700'}`}
                >
                    <span>🎓</span> Learning Mode
                </button>
            </div>
        </div>
      </header>

      {/* Main Layout */}
      <div className="flex flex-1 overflow-hidden relative">
        <main className={`flex-1 flex flex-col relative transition-all duration-300 ease-in-out ${learningMode && sidebarOpen ? 'mr-80' : ''}`}>
            
            {/* Conditional: Processing Pipeline Visualizer */}
            {learningMode && processingState.status !== 'idle' && (
                <div className="shrink-0 z-30 shadow-sm relative">
                    <ProcessingPipeline state={processingState} />
                </div>
            )}

            {!isGraphReady ? (
                <div className="flex-1 overflow-y-auto bg-slate-50">
                     <div className="flex items-center justify-center min-h-[500px] h-full">
                        <PDFUploader onUpload={handleUpload} processingState={processingState} logs={logs} />
                     </div>
                </div>
            ) : (
                <>
                    <div className="flex-1 relative bg-white overflow-hidden">
                        <GraphVisualization 
                            nodes={graphData.nodes} 
                            links={graphData.links} 
                            highlightedIds={highlightedIds}
                            searchPhase={searchPhase}
                            resultScores={resultScores}
                        />
                        <AnswerDisplay answer={answer} loading={isAnswering} />
                    </div>

                    {/* Conditional: Hybrid Search Explainer */}
                    {learningMode && searchResults.length > 0 && (
                        <div className="shrink-0 max-h-[35vh] overflow-y-auto border-t border-gray-200 bg-white shadow-[0_-4px_6px_-1px_rgba(0,0,0,0.1)] z-20">
                             <HybridSearchExplainer results={searchResults} />
                        </div>
                    )}
                    
                    <div className="shrink-0 z-30">
                         <QueryInterface onSearch={handleSearch} disabled={isAnswering} />
                    </div>
                </>
            )}
            
            {/* Footer Metrics */}
            <div className="shrink-0 z-40">
                <MetricsDashboard metrics={metrics} />
            </div>
        </main>

        {/* Educational Sidebar */}
        {learningMode && (
             <EducationalSidebar 
                isOpen={sidebarOpen} 
                state={processingState}
                onToggle={() => setSidebarOpen(!sidebarOpen)}
             />
        )}
      </div>

      {/* Modals */}
      <Neo4jConfig 
        isOpen={neo4jModalOpen} 
        onClose={() => setNeo4jModalOpen(false)}
        onConnected={setNeo4jConnected}
        isConnected={neo4jConnected}
      />
    </div>
  );
};

export default App;