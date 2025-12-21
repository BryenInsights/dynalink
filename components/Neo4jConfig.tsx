import React, { useState } from 'react';
import { connectToNeo4j, disconnectNeo4j } from '../services/neo4jService';

interface Neo4jConfigProps {
  isOpen: boolean;
  onClose: () => void;
  onConnected: (status: boolean) => void;
  isConnected: boolean;
}

const Neo4jConfig: React.FC<Neo4jConfigProps> = ({ isOpen, onClose, onConnected, isConnected }) => {
  const [uri, setUri] = useState('neo4j+s://5084bd3f.databases.neo4j.io');
  const [user, setUser] = useState('neo4j');
  const [password, setPassword] = useState('9YFKlMuAp3tAnRq_PUvJ3BRZrELjGC82pJIzjsoPg1g');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleConnect = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      await connectToNeo4j(uri, user, password);
      onConnected(true);
      onClose();
    } catch (err: any) {
      setError(err.message || "Failed to connect. Check credentials.");
      onConnected(false);
    } finally {
      setLoading(false);
    }
  };

  const handleDisconnect = async () => {
      await disconnectNeo4j();
      onConnected(false);
      onClose();
  };

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-[60] flex items-center justify-center p-4">
      <div className="bg-white rounded-xl shadow-2xl max-w-md w-full overflow-hidden animate-in zoom-in-95 duration-200">
        <div className="bg-slate-900 px-6 py-4 flex justify-between items-center">
          <div className="flex items-center gap-2">
            <div className="bg-white p-1 rounded-md">
                 <img src="https://dist.neo4j.com/wp-content/uploads/20210423062553/neo4j-icon-color.png" alt="Neo4j" className="w-5 h-5" />
            </div>
            <h3 className="text-white font-bold">Neo4j Connection</h3>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-white">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
          </button>
        </div>

        <div className="p-6">
          <p className="text-sm text-gray-600 mb-4">
            Connect to your Neo4j Aura instance to persist the knowledge graph. 
            Data will be synced automatically when the graph is built.
          </p>

          <form onSubmit={handleConnect} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">Connection URI</label>
              <input 
                type="text" 
                value={uri}
                onChange={e => setUri(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder="neo4j+s://..."
              />
            </div>
            
            <div className="grid grid-cols-2 gap-4">
                <div>
                    <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">Username</label>
                    <input 
                        type="text" 
                        value={user}
                        onChange={e => setUser(e.target.value)}
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500"
                        placeholder="neo4j"
                    />
                </div>
                <div>
                    <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">Password</label>
                    <input 
                        type="password" 
                        value={password}
                        onChange={e => setPassword(e.target.value)}
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500"
                        placeholder="••••••••"
                    />
                </div>
            </div>

            {error && (
                <div className="p-3 bg-red-50 text-red-600 text-xs rounded-lg border border-red-100 flex items-start gap-2">
                    <svg className="w-4 h-4 shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                    {error}
                </div>
            )}

            <div className="flex gap-3 pt-2">
                {isConnected ? (
                     <button 
                        type="button"
                        onClick={handleDisconnect}
                        className="flex-1 px-4 py-2 bg-red-50 text-red-600 font-semibold rounded-lg hover:bg-red-100 transition-colors text-sm"
                     >
                        Disconnect
                     </button>
                ) : (
                    <button 
                        type="submit" 
                        disabled={loading}
                        className="flex-1 px-4 py-2 bg-blue-600 text-white font-semibold rounded-lg hover:bg-blue-700 transition-colors text-sm disabled:opacity-50 flex justify-center items-center gap-2"
                    >
                        {loading ? 'Connecting...' : 'Connect'}
                    </button>
                )}
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};

export default Neo4jConfig;