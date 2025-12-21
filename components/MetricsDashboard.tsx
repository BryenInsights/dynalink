import React from 'react';
import { AppMetrics } from '../types';

interface MetricsDashboardProps {
  metrics: AppMetrics;
}

const MetricsDashboard: React.FC<MetricsDashboardProps> = ({ metrics }) => {
  return (
    <div className="w-full bg-slate-900 text-white border-t border-slate-700 p-2 flex justify-between items-center text-xs font-mono shadow-inner">
        <div className="flex gap-6 px-4 overflow-x-auto">
            <div className="flex flex-col whitespace-nowrap">
                <span className="text-slate-400 uppercase text-[10px] tracking-wider mb-0.5">Doc Structure</span>
                <span className="text-emerald-400 font-bold">{metrics.pdfPages} Pages / {metrics.totalChunks} Chunks</span>
            </div>
            <div className="flex flex-col whitespace-nowrap">
                <span className="text-slate-400 uppercase text-[10px] tracking-wider mb-0.5">Graph Stats</span>
                <span className="text-blue-400 font-bold">Density: {metrics.graphDensity.toFixed(3)}</span>
            </div>
            <div className="flex flex-col whitespace-nowrap">
                <span className="text-slate-400 uppercase text-[10px] tracking-wider mb-0.5">Context Usage</span>
                <span className="text-yellow-400 font-bold">{metrics.chunksUsed} Chunks Retrieved</span>
            </div>
             <div className="flex flex-col whitespace-nowrap">
                <span className="text-slate-400 uppercase text-[10px] tracking-wider mb-0.5">Last Query</span>
                <span className="text-purple-400 font-bold">{metrics.lastQueryTime > 0 ? `${metrics.lastQueryTime.toFixed(2)}s` : '--'}</span>
            </div>
        </div>
        <div className="px-4 text-slate-500 hidden md:block whitespace-nowrap opacity-60">
            DynaLink v1.0
        </div>
    </div>
  );
};

export default MetricsDashboard;