import React, { useEffect, useState } from 'react';
import { checkBackendHealth } from '../services/api';
import { HealthStatus } from '../types';
import { CheckCircle2, XCircle, RefreshCw, Server, Cpu, MapPin, Clock, ShieldCheck } from 'lucide-react';

export const HealthStatusCard: React.FC = () => {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [latencyMs, setLatencyMs] = useState<number | null>(null);

  const fetchHealth = async () => {
    setLoading(true);
    setError(null);
    const start = performance.now();
    try {
      const data = await checkBackendHealth();
      const end = performance.now();
      setLatencyMs(Math.round(end - start));
      setHealth(data);
    } catch (err: any) {
      setError(err.message || 'Failed to connect to FastAPI backend');
      setHealth(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHealth();
  }, []);

  return (
    <div className="w-full max-w-4xl mx-auto bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-2xl shadow-blue-950/20">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-6 border-b border-slate-800 gap-4">
        <div className="flex items-center space-x-3">
          <div className="p-3 bg-blue-600/10 border border-blue-500/20 rounded-xl text-blue-400">
            <Server className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
              Backend Service Gateway
              {health && (
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  Online
                </span>
              )}
            </h2>
            <p className="text-sm text-slate-400">FastAPI ASGI Gateway & Algorithm Engine</p>
          </div>
        </div>

        <button
          onClick={fetchHealth}
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-all duration-200 disabled:opacity-50"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          {loading ? 'Probing...' : 'Re-check Connection'}
        </button>
      </div>

      <div className="mt-6">
        {loading && !health && (
          <div className="py-12 flex flex-col items-center justify-center text-slate-400">
            <RefreshCw className="w-8 h-8 animate-spin text-blue-500 mb-3" />
            <p className="text-sm font-medium">Connecting to http://127.0.0.1:8000/api/health...</p>
          </div>
        )}

        {error && (
          <div className="p-4 bg-red-950/40 border border-red-800/50 rounded-xl flex items-start gap-3 text-red-200">
            <XCircle className="w-5 h-5 text-red-400 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold text-sm">Connection Error</p>
              <p className="text-xs text-red-300 mt-1">{error}</p>
              <p className="text-xs text-slate-400 mt-2">
                Ensure the backend server is running on port 8000 via:
                <code className="ml-1 px-1.5 py-0.5 bg-slate-800 rounded text-slate-200 font-mono">
                  python run_backend.py
                </code>
              </p>
            </div>
          </div>
        )}

        {health && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-slate-950/60 border border-slate-800/80 rounded-xl p-4">
              <div className="flex items-center justify-between text-slate-400 mb-2">
                <span className="text-xs font-semibold uppercase tracking-wider">Gateway Status</span>
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              </div>
              <p className="text-lg font-bold text-white capitalize">{health.status}</p>
              <p className="text-xs text-emerald-400/90 mt-1 flex items-center gap-1">
                <ShieldCheck className="w-3.5 h-3.5" /> Health check verified
              </p>
            </div>

            <div className="bg-slate-950/60 border border-slate-800/80 rounded-xl p-4">
              <div className="flex items-center justify-between text-slate-400 mb-2">
                <span className="text-xs font-semibold uppercase tracking-wider">Round-Trip Latency</span>
                <Clock className="w-4 h-4 text-blue-400" />
              </div>
              <p className="text-lg font-bold text-white">{latencyMs !== null ? `${latencyMs} ms` : 'N/A'}</p>
              <p className="text-xs text-slate-400 mt-1">Direct local loopback</p>
            </div>

            <div className="bg-slate-950/60 border border-slate-800/80 rounded-xl p-4">
              <div className="flex items-center justify-between text-slate-400 mb-2">
                <span className="text-xs font-semibold uppercase tracking-wider">Study Area</span>
                <MapPin className="w-4 h-4 text-amber-400" />
              </div>
              <p className="text-lg font-bold text-white truncate">{health.active_area}</p>
              <p className="text-xs text-slate-400 mt-1">Dhaka Metropolitan Grid</p>
            </div>

            <div className="bg-slate-950/60 border border-slate-800/80 rounded-xl p-4">
              <div className="flex items-center justify-between text-slate-400 mb-2">
                <span className="text-xs font-semibold uppercase tracking-wider">Runtime Platform</span>
                <Cpu className="w-4 h-4 text-purple-400" />
              </div>
              <p className="text-lg font-bold text-white">Python {health.environment.python_version}</p>
              <p className="text-xs text-slate-400 mt-1">
                {health.environment.os} ({health.environment.architecture})
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

