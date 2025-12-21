import React, { useRef, useEffect } from 'react';
import { ProcessingState, LogEntry } from '../types';

interface PDFUploaderProps {
  onUpload: (file: File) => void;
  processingState: ProcessingState;
  logs?: LogEntry[];
}

const PDFUploader: React.FC<PDFUploaderProps> = ({ onUpload, processingState, logs = [] }) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const logsEndRef = useRef<HTMLDivElement>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      onUpload(e.target.files[0]);
    }
  };

  // Auto-scroll logs
  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  const isProcessing = processingState.status !== 'idle' && processingState.status !== 'complete' && processingState.status !== 'error';

  return (
    <div className="w-full max-w-2xl mx-auto p-6 flex flex-col gap-6">
      
      {/* Upload Card */}
      <div className="bg-white rounded-xl shadow-lg border border-gray-100 p-8 text-center transition-all duration-300">
        <h2 className="text-2xl font-bold text-gray-800 mb-2">Knowledge Graph Generator</h2>
        <p className="text-sm text-gray-500 mb-6">Upload a PDF to visualize and chat with your document.</p>
        
        {!isProcessing && processingState.status !== 'complete' && (
          <div className="relative border-2 border-dashed border-gray-300 rounded-lg p-10 hover:bg-gray-50 transition-colors cursor-pointer group"
               onClick={() => fileInputRef.current?.click()}>
            <input 
              type="file" 
              ref={fileInputRef} 
              accept=".pdf" 
              className="hidden" 
              onChange={handleFileChange} 
            />
            <div className="flex flex-col items-center group-hover:scale-105 transition-transform">
              <div className="p-3 bg-orange-50 rounded-full mb-4">
                  <svg className="w-16 h-16 text-[#f0640f]" viewBox="0 0 100 100" fill="none" stroke="currentColor" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round">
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
              <span className="text-gray-700 font-medium">Click to Upload PDF</span>
              <span className="text-xs text-gray-400 mt-1">Supports standard PDF documents</span>
            </div>
          </div>
        )}

        {isProcessing && (
          <div className="mt-2">
            <div className="flex justify-between text-xs font-semibold text-blue-600 mb-2">
              <span className="uppercase tracking-wider">{processingState.status}...</span>
              <span>{Math.round(processingState.progress)}%</span>
            </div>
            <div className="w-full bg-gray-100 rounded-full h-2.5 overflow-hidden">
              <div 
                className="bg-blue-600 h-2.5 rounded-full transition-all duration-300 shadow-[0_0_10px_rgba(37,99,235,0.5)]" 
                style={{ width: `${processingState.progress}%` }}
              ></div>
            </div>
          </div>
        )}
        
        {processingState.status === 'error' && (
           <div className="mt-4 p-4 bg-red-50 text-red-600 rounded-lg text-sm flex items-start text-left border border-red-100">
             <svg className="w-5 h-5 mr-2 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
             <div className="flex-1">
                 <p className="font-semibold">Processing Failed</p>
                 <p>{processingState.message}</p>
                 <button 
                   onClick={() => window.location.reload()}
                   className="mt-2 text-blue-600 hover:text-blue-800 underline text-xs font-semibold"
                 >
                   Try Again
                 </button>
             </div>
           </div>
        )}
      </div>

      {/* Real-time Data Science Console */}
      {logs.length > 0 && (
          <div className="bg-slate-900 rounded-xl shadow-2xl overflow-hidden border border-slate-700 flex flex-col h-64 animate-in fade-in slide-in-from-bottom-4 duration-500">
              <div className="bg-slate-800 px-4 py-2 flex items-center justify-between border-b border-slate-700">
                  <div className="flex items-center gap-2">
                      <div className="flex gap-1.5">
                          <div className="w-2.5 h-2.5 rounded-full bg-red-500"></div>
                          <div className="w-2.5 h-2.5 rounded-full bg-yellow-500"></div>
                          <div className="w-2.5 h-2.5 rounded-full bg-green-500"></div>
                      </div>
                      <span className="text-xs text-slate-400 font-mono ml-2">Pipeline Console</span>
                  </div>
                  <span className="text-[10px] text-slate-500 font-mono">LIVE</span>
              </div>
              
              <div className="flex-1 overflow-y-auto p-4 font-mono text-xs custom-scrollbar">
                  {logs.map((log, index) => (
                      <div key={index} className="mb-1.5 flex items-start">
                          <span className="text-slate-500 mr-3 flex-shrink-0 select-none">[{log.timestamp}]</span>
                          <span className={`${
                              log.type === 'metric' ? 'text-cyan-400' : 
                              log.type === 'success' ? 'text-green-400' : 
                              log.type === 'warning' ? 'text-red-400' : 'text-slate-300'
                          }`}>
                              {log.type === 'metric' && <span className="text-cyan-600 mr-1">➜</span>}
                              {log.type === 'success' && <span className="text-green-600 mr-1">✓</span>}
                              {log.message}
                          </span>
                      </div>
                  ))}
                  <div ref={logsEndRef} />
              </div>
          </div>
      )}
    </div>
  );
};

export default PDFUploader;