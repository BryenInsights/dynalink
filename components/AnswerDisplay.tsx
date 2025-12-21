import React from 'react';

interface AnswerDisplayProps {
  answer: string | null;
  loading: boolean;
}

const AnswerDisplay: React.FC<AnswerDisplayProps> = ({ answer, loading }) => {
  if (!answer && !loading) return null;

  return (
    <div className="absolute top-20 right-4 w-96 max-h-[calc(100%-6rem)] z-10 bg-white rounded-xl shadow-2xl border border-indigo-100 flex flex-col overflow-hidden animate-in fade-in slide-in-from-right-4 duration-300 ring-1 ring-black/5">
        <div className="bg-indigo-600 px-4 py-3 flex justify-between items-center shadow-sm shrink-0">
            <h3 className="text-white font-bold text-sm tracking-wide">Gemini Answer</h3>
            {loading && <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>}
        </div>
        
        <div className="p-5 overflow-y-auto custom-scrollbar bg-white min-h-[100px]">
            {loading ? (
                <div className="space-y-4 pt-2">
                    <div className="h-2 bg-slate-100 rounded w-3/4 animate-pulse"></div>
                    <div className="h-2 bg-slate-100 rounded w-full animate-pulse delay-75"></div>
                    <div className="h-2 bg-slate-100 rounded w-5/6 animate-pulse delay-150"></div>
                </div>
            ) : (
                <div className="prose prose-sm prose-slate max-w-none">
                    <p className="whitespace-pre-wrap leading-relaxed text-slate-700">{answer}</p>
                </div>
            )}
        </div>
    </div>
  );
};

export default AnswerDisplay;