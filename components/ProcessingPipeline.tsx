import React from 'react';
import { ProcessingState } from '../types';

interface ProcessingPipelineProps {
  state: ProcessingState;
}

const ProcessingPipeline: React.FC<ProcessingPipelineProps> = ({ state }) => {
  const steps = [
    { id: 'parsing', label: 'PDF Extraction', icon: '📄' },
    { id: 'structuring', label: 'Section Detection', icon: '🔍' },
    { id: 'chunking', label: 'Chunking', icon: '✂️' }, 
    { id: 'embedding', label: 'Embedding', icon: '🧮' },
    { id: 'complete', label: 'Graph Build', icon: '🕸️' }
  ];

  // Determine active step index
  let activeIndex = -1;
  if (state.status === 'complete') activeIndex = 5;
  else if (state.status === 'error') activeIndex = -1;
  else activeIndex = steps.findIndex(s => s.id === state.status);
  
  return (
    <div className="w-full bg-white border-b border-gray-200 p-4">
      <div className="max-w-4xl mx-auto">
        <div className="flex justify-between items-center relative">
          {/* Progress Bar Background */}
          <div className="absolute left-0 top-1/2 transform -translate-y-1/2 w-full h-1 bg-gray-200 -z-10 rounded"></div>
          
          {/* Active Progress Bar */}
          <div 
            className="absolute left-0 top-1/2 transform -translate-y-1/2 h-1 bg-blue-500 -z-10 rounded transition-all duration-500 ease-out"
            style={{ width: `${Math.max(0, (activeIndex / (steps.length - 1)) * 100)}%` }}
          ></div>

          {steps.map((step, index) => {
            const isActive = index === activeIndex;
            const isCompleted = index < activeIndex;

            return (
              <div key={step.id} className="flex flex-col items-center">
                <div 
                  className={`w-10 h-10 rounded-full flex items-center justify-center border-2 transition-all duration-500 z-10 bg-white
                    ${isActive ? 'border-blue-500 scale-110 shadow-lg' : isCompleted ? 'border-green-500 text-green-500' : 'border-gray-300 text-gray-300'}
                  `}
                >
                  <span className="text-lg transition-transform duration-300 transform">
                      {isCompleted ? '✓' : step.icon}
                  </span>
                </div>
                <span className={`mt-2 text-xs font-medium transition-colors duration-300 ${isActive ? 'text-blue-600' : 'text-gray-500'}`}>
                  {step.label}
                </span>
                {isActive && (
                    <span className="text-[10px] text-blue-400 animate-pulse mt-0.5">Processing...</span>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};

export default ProcessingPipeline;