import React, { useState } from 'react';
import { ProcessingState } from '../types';

interface EducationalSidebarProps {
  isOpen: boolean;
  state: ProcessingState;
  onToggle: () => void;
}

const EducationalSidebar: React.FC<EducationalSidebarProps> = ({ isOpen, state, onToggle }) => {
  const [activeTab, setActiveTab] = useState<'status' | 'glossary'>('status');

  if (!isOpen) {
    return (
      <button 
        onClick={onToggle}
        className="fixed right-0 top-24 bg-white shadow-lg border-l border-t border-b border-gray-200 p-2 rounded-l-lg z-50 hover:bg-gray-50"
      >
        <span className="writing-vertical text-xs font-bold text-gray-500">LEARN MORE</span>
      </button>
    );
  }

  const getStatusContent = () => {
    switch (state.status) {
      case 'idle':
        return {
          title: "Ready to Learn",
          text: "Upload a PDF to start the DynaLink pipeline. We will extract text, analyze structure with Gemini, chunk content, create vector embeddings, and build a knowledge graph."
        };
      case 'parsing':
        return {
          title: "1. PDF Extraction",
          text: "We are using pdf.js to read the raw binary data. Preserving page numbers is crucial for citations later. Unlike simple text copy-paste, this programmatic extraction handles layout flow."
        };
      case 'structuring':
        return {
          title: "2. Structure Analysis",
          text: "Gemini 1.5 Flash is reading the text to identify logical sections (Chapters, Headers). This gives our graph its 'skeleton' (Ring 1). Standard RAG skips this and loses document hierarchy."
        };
      case 'embedding':
        return {
          title: "3. Vector Embedding",
          text: "Converting text chunks into 768-dimensional numbers using 'text-embedding-004'. This allows the computer to understand 'meaning' rather than just matching keywords."
        };
      case 'complete':
        return {
          title: "Knowledge Graph Ready",
          text: "The graph is built! Blue node is the Doc, Green are Sections, Gray are Chunks. Try searching to see Hybrid Search in action."
        };
      default:
        return { title: "Processing...", text: "Please wait." };
    }
  };

  const statusContent = getStatusContent();

  return (
    <div className="fixed right-0 top-0 h-full w-80 bg-white shadow-2xl border-l border-gray-200 z-50 flex flex-col pt-16">
      <div className="absolute top-4 right-4">
        <button onClick={onToggle} className="text-gray-400 hover:text-gray-600">
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
        </button>
      </div>

      <div className="flex border-b border-gray-100">
        <button 
            className={`flex-1 py-3 text-sm font-medium ${activeTab === 'status' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500'}`}
            onClick={() => setActiveTab('status')}
        >
            What's Happening?
        </button>
        <button 
            className={`flex-1 py-3 text-sm font-medium ${activeTab === 'glossary' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500'}`}
            onClick={() => setActiveTab('glossary')}
        >
            Glossary
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-6 bg-slate-50">
        {activeTab === 'status' ? (
            <div className="space-y-6">
                <div className="bg-blue-50 p-4 rounded-xl border border-blue-100">
                    <h3 className="font-bold text-blue-800 text-lg mb-2">{statusContent.title}</h3>
                    <p className="text-sm text-blue-900 leading-relaxed">{statusContent.text}</p>
                </div>
                
                <div className="space-y-4">
                    <h4 className="font-bold text-gray-700 border-b pb-2">Key Concepts</h4>
                    
                    <div className="bg-white p-3 rounded-lg border border-gray-200 shadow-sm">
                        <span className="text-2xl mb-2 block">🕸️</span>
                        <h5 className="font-bold text-sm">Why a Graph?</h5>
                        <p className="text-xs text-gray-500 mt-1">
                            Flat vector stores lose context. By linking Chunks (Gray) to Sections (Green), we can retrieve the "parent context" even if the query only matches a specific detail.
                        </p>
                    </div>

                     <div className="bg-white p-3 rounded-lg border border-gray-200 shadow-sm">
                        <span className="text-2xl mb-2 block">⚡</span>
                        <h5 className="font-bold text-sm">Hybrid Search</h5>
                        <p className="text-xs text-gray-500 mt-1">
                            We combine <strong>Semantic</strong> (meaning) and <strong>Keyword</strong> (exact match) scores. This fixes the common issue where vector search misses specific acronyms or names.
                        </p>
                    </div>
                </div>
            </div>
        ) : (
            <div className="space-y-4">
                {[
                    { t: 'Chunking', d: 'Splitting text into small, overlapping pieces (300-500 tokens) so they fit in the AI model.' },
                    { t: 'Embedding', d: 'Converting text into a vector (list of numbers). Similar meanings = mathematically close vectors.' },
                    { t: 'Graph RAG', d: 'Retrieval Augmented Generation that uses graph structures (hierarchy/relationships) to find better context.' },
                    { t: 'Cosine Similarity', d: 'The math used to measure how similar two vectors are.' }
                ].map((item, i) => (
                    <div key={i} className="bg-white p-3 rounded-lg border border-gray-200">
                        <h5 className="font-bold text-sm text-gray-800">{item.t}</h5>
                        <p className="text-xs text-gray-600 mt-1">{item.d}</p>
                    </div>
                ))}
            </div>
        )}
      </div>
    </div>
  );
};

export default EducationalSidebar;