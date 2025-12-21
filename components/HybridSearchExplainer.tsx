import React from 'react';
import { SearchResult } from '../types';

interface HybridSearchExplainerProps {
  results: SearchResult[];
}

const HybridSearchExplainer: React.FC<HybridSearchExplainerProps> = ({ results }) => {
  if (results.length === 0) return null;

  return (
    <div className="bg-slate-50 border-t border-b border-gray-200 p-6 animate-in slide-in-from-top-4 fade-in duration-500">
      <div className="max-w-6xl mx-auto">
        <div className="text-center mb-6">
          <h3 className="text-xl font-bold text-gray-800">Hybrid Search Logic</h3>
          <p className="text-sm text-gray-500">Combining Semantic Meaning (70%) + Keyword Matching (30%)</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Semantic Column */}
          <div className="bg-white rounded-xl shadow-sm border border-blue-100 p-4">
            <div className="flex items-center gap-2 mb-4 border-b border-blue-50 pb-2">
              <span className="text-xl">🧠</span>
              <div>
                <h4 className="font-bold text-gray-800">Semantic Search</h4>
                <p className="text-xs text-gray-500">Vector Cosine Similarity</p>
              </div>
            </div>
            <div className="space-y-3">
              {results.slice(0, 3).map((res, i) => (
                <div key={`sem-${i}`} className="text-sm">
                  <div className="flex justify-between mb-1">
                    <span className="text-gray-600 truncate w-2/3">...{res.content.substring(0, 20)}...</span>
                    <span className="font-mono text-blue-600">{(res.breakdown.semantic * 100).toFixed(0)}%</span>
                  </div>
                  <div className="w-full bg-gray-100 rounded-full h-1.5">
                    <div className="bg-blue-500 h-1.5 rounded-full" style={{ width: `${res.breakdown.semantic * 100}%` }}></div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Keyword Column */}
          <div className="bg-white rounded-xl shadow-sm border border-yellow-100 p-4">
            <div className="flex items-center gap-2 mb-4 border-b border-yellow-50 pb-2">
              <span className="text-xl">🔤</span>
              <div>
                <h4 className="font-bold text-gray-800">Keyword Search</h4>
                <p className="text-xs text-gray-500">Exact Word Matches</p>
              </div>
            </div>
            <div className="space-y-3">
              {results.slice(0, 3).map((res, i) => (
                <div key={`kw-${i}`} className="text-sm">
                  <div className="flex justify-between mb-1">
                     <span className="text-gray-600 truncate w-2/3">
                        {res.matches.length > 0 ? `Matches: "${res.matches[0]}"` : "No exact matches"}
                     </span>
                    <span className="font-mono text-yellow-600">{(res.breakdown.keyword * 100).toFixed(0)}%</span>
                  </div>
                  <div className="w-full bg-gray-100 rounded-full h-1.5">
                    <div className="bg-yellow-500 h-1.5 rounded-full" style={{ width: `${res.breakdown.keyword * 100}%` }}></div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Fusion Column */}
          <div className="bg-white rounded-xl shadow-sm border border-purple-100 p-4 relative overflow-hidden">
            <div className="absolute top-0 right-0 p-1 bg-purple-100 rounded-bl-lg text-[10px] text-purple-700 font-bold">WINNER</div>
            <div className="flex items-center gap-2 mb-4 border-b border-purple-50 pb-2">
              <span className="text-xl">⚡</span>
              <div>
                <h4 className="font-bold text-gray-800">Hybrid Fusion</h4>
                <p className="text-xs text-gray-500">Weighted Score</p>
              </div>
            </div>
            <div className="space-y-3">
              {results.slice(0, 3).map((res, i) => (
                <div key={`hyb-${i}`} className="text-sm">
                  <div className="flex justify-between mb-1">
                    <span className="font-bold text-gray-700">Rank #{i+1}</span>
                    <span className="font-mono text-purple-600 font-bold">{(res.score * 100).toFixed(1)}</span>
                  </div>
                  <div className="w-full bg-gray-100 rounded-full h-2 flex overflow-hidden">
                    <div className="bg-blue-500 h-full" style={{ width: `${(res.breakdown.semanticWeighted / res.score) * 100}%` }}></div>
                    <div className="bg-yellow-500 h-full" style={{ width: `${(res.breakdown.keywordWeighted / res.score) * 100}%` }}></div>
                  </div>
                  <div className="flex justify-between text-[10px] text-gray-400 mt-0.5">
                    <span>Semantic Contrib.</span>
                    <span>Keyword Contrib.</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default HybridSearchExplainer;
