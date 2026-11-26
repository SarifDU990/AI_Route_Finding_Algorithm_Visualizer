import React, { useState } from 'react';
import { useVisualizerStore } from '../../stores/visualizerStore';
import {
  BarChart3,
  Award,
  Zap,
  Compass,
  AlertTriangle,
  Play,
  RotateCcw,
  Sparkles,
  TrendingDown
} from 'lucide-react';

export const AlgorithmComparisonPanel: React.FC = () => {
  const {
    source,
    destination,
    comparisonData,
    isLoadingComparison,
    comparisonError,
    runComparison
  } = useVisualizerStore();

  const [activeChartMetric, setActiveChartMetric] = useState<'nodes_expanded' | 'execution_time_ms' | 'path_cost' | 'path_distance_m'>('nodes_expanded');

  const handleRunComparison = () => {
    runComparison();
  };

  const results = comparisonData?.results || [];

  // Find minimums for highlighting
  const minNodes = results.length > 0 ? Math.min(...results.filter(r => r.solution_found).map(r => r.nodes_expanded)) : 0;
  const minTime = results.length > 0 ? Math.min(...results.filter(r => r.solution_found).map(r => r.execution_time_ms)) : 0;
  const minCost = results.length > 0 ? Math.min(...results.filter(r => r.solution_found).map(r => r.path_cost)) : 0;
  const minDistance = results.length > 0 ? Math.min(...results.filter(r => r.solution_found).map(r => r.path_distance_m)) : 0;

  // Max value for bar chart scaling
  const maxMetricValue = Math.max(1, ...results.map(r => (r as any)[activeChartMetric] || 0));

  const metricLabels: Record<string, string> = {
    nodes_expanded: 'Nodes Expanded (Fewer is more efficient)',
    execution_time_ms: 'Execution Time in Milliseconds (Faster is better)',
    path_cost: 'Total Objective Cost (Lower is better)',
    path_distance_m: 'Physical Path Distance in Meters'
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-xl space-y-6">
      {/* Header Banner */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div className="flex items-center space-x-3">
          <div className="p-2.5 bg-blue-600/10 border border-blue-500/20 rounded-xl text-blue-400">
            <BarChart3 className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              Multi-Algorithm Comparative Analysis Studio
              <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">
                Phase 7 Engine
              </span>
            </h3>
            <p className="text-xs text-slate-400">
              Synchronously execute all 6 search algorithms under identical network constraints and topological states.
            </p>
          </div>
        </div>

        {/* Action Button */}
        <div className="flex items-center gap-3">
          <button
            onClick={handleRunComparison}
            disabled={isLoadingComparison || !source || !destination}
            className="inline-flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 disabled:opacity-50 text-white rounded-xl text-xs font-bold transition-all shadow-lg shadow-blue-600/20"
          >
            {isLoadingComparison ? (
              <>
                <RotateCcw className="w-4 h-4 animate-spin" />
                Executing 6 Algorithms...
              </>
            ) : (
              <>
                <Play className="w-4 h-4 fill-white" />
                Run Multi-Algorithm Comparison
              </>
            )}
          </button>
        </div>
      </div>

      {/* Validation Prompt if Source/Dest not selected */}
      {(!source || !destination) && (
        <div className="p-4 bg-slate-950/60 border border-slate-800 rounded-xl text-xs text-amber-300 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
          <span>Please select both a <strong>Source (Origin)</strong> and <strong>Destination (Goal)</strong> on the Leaflet map to enable full comparison.</span>
        </div>
      )}

      {/* Error alert if any */}
      {comparisonError && (
        <div className="p-3 bg-red-950/40 border border-red-500/30 rounded-xl text-red-300 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0 text-red-400" />
          <span>{comparisonError}</span>
        </div>
      )}

      {/* Winners Summary Cards */}
      {comparisonData && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div className="p-3 bg-slate-950 border border-slate-800 rounded-xl space-y-1">
            <span className="text-[10px] uppercase font-bold text-slate-400 flex items-center gap-1">
              <Award className="w-3 h-3 text-amber-400" /> Lowest Cost Path
            </span>
            <p className="text-sm font-bold text-amber-400 font-mono">
              {comparisonData.best_cost_algorithm}
            </p>
            <p className="text-[10px] text-slate-400">Absolute optimal path cost</p>
          </div>

          <div className="p-3 bg-slate-950 border border-slate-800 rounded-xl space-y-1">
            <span className="text-[10px] uppercase font-bold text-slate-400 flex items-center gap-1">
              <Zap className="w-3 h-3 text-cyan-400" /> Fastest Runtime
            </span>
            <p className="text-sm font-bold text-cyan-400 font-mono">
              {comparisonData.fastest_algorithm}
            </p>
            <p className="text-[10px] text-slate-400">Lowest execution time</p>
          </div>

          <div className="p-3 bg-slate-950 border border-slate-800 rounded-xl space-y-1">
            <span className="text-[10px] uppercase font-bold text-slate-400 flex items-center gap-1">
              <TrendingDown className="w-3 h-3 text-emerald-400" /> Fewest Expansions
            </span>
            <p className="text-sm font-bold text-emerald-400 font-mono">
              {comparisonData.fewest_expanded_nodes_algorithm}
            </p>
            <p className="text-[10px] text-slate-400">Highest search efficiency</p>
          </div>

          <div className="p-3 bg-slate-950 border border-slate-800 rounded-xl space-y-1">
            <span className="text-[10px] uppercase font-bold text-slate-400 flex items-center gap-1">
              <Compass className="w-3 h-3 text-blue-400" /> Shortest Distance
            </span>
            <p className="text-sm font-bold text-blue-400 font-mono">
              {comparisonData.shortest_distance_algorithm}
            </p>
            <p className="text-[10px] text-slate-400">Minimum geometric span</p>
          </div>
        </div>
      )}

      {/* Comparison Table */}
      {results.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950/60">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-800 bg-slate-900/80 text-slate-300 font-semibold">
                <th className="p-3">Algorithm</th>
                <th className="p-3">Category</th>
                <th className="p-3">Nodes Expanded</th>
                <th className="p-3">Nodes Generated</th>
                <th className="p-3">Max Frontier</th>
                <th className="p-3">Execution Time</th>
                <th className="p-3">Path Distance</th>
                <th className="p-3">Path Cost</th>
                <th className="p-3">Travel Time</th>
                <th className="p-3">Hops</th>
                <th className="p-3">Optimality</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {results.map((r) => {
                const isBestNodes = r.nodes_expanded === minNodes && r.solution_found;
                const isBestTime = r.execution_time_ms === minTime && r.solution_found;
                const isBestCost = r.path_cost === minCost && r.solution_found;
                const isBestDist = r.path_distance_m === minDistance && r.solution_found;

                return (
                  <tr key={r.algorithm} className="hover:bg-slate-900/40 transition-colors">
                    <td className="p-3 font-bold text-white flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full bg-blue-500"></span>
                      {r.name}
                    </td>
                    <td className="p-3 text-slate-400">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-semibold ${
                        r.category === 'Informed' ? 'bg-indigo-950/60 text-indigo-300 border border-indigo-500/30' : 'bg-slate-800 text-slate-300'
                      }`}>
                        {r.category}
                      </span>
                    </td>
                    <td className="p-3 font-mono">
                      <span className={isBestNodes ? 'font-bold text-emerald-400 bg-emerald-950/40 px-1.5 py-0.5 rounded' : 'text-slate-300'}>
                        {r.nodes_expanded.toLocaleString()}
                      </span>
                    </td>
                    <td className="p-3 font-mono text-slate-300">
                      {r.nodes_generated.toLocaleString()}
                    </td>
                    <td className="p-3 font-mono text-slate-400">
                      {r.max_frontier_size.toLocaleString()}
                    </td>
                    <td className="p-3 font-mono">
                      <span className={isBestTime ? 'font-bold text-cyan-400 bg-cyan-950/40 px-1.5 py-0.5 rounded' : 'text-slate-300'}>
                        {r.execution_time_ms.toFixed(2)} ms
                      </span>
                    </td>
                    <td className="p-3 font-mono">
                      <span className={isBestDist ? 'font-bold text-blue-400 bg-blue-950/40 px-1.5 py-0.5 rounded' : 'text-slate-300'}>
                        {r.path_distance_m.toFixed(1)} m
                      </span>
                    </td>
                    <td className="p-3 font-mono">
                      <span className={isBestCost ? 'font-bold text-amber-400 bg-amber-950/40 px-1.5 py-0.5 rounded' : 'text-slate-300'}>
                        {r.path_cost.toFixed(2)}
                      </span>
                    </td>
                    <td className="p-3 font-mono text-slate-300">
                      {r.path_travel_time_s.toFixed(1)} s
                    </td>
                    <td className="p-3 font-mono text-slate-400">
                      {r.hops_count}
                    </td>
                    <td className="p-3 text-[11px] text-slate-300">
                      {r.optimality}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Interactive Bar Chart Visualization */}
      {results.length > 0 && (
        <div className="bg-slate-950/60 border border-slate-800 rounded-xl p-4 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <span className="text-xs font-bold text-white flex items-center gap-1.5">
              <BarChart3 className="w-3.5 h-3.5 text-blue-400" />
              Comparative Metric Visualizer: <span className="text-cyan-400">{metricLabels[activeChartMetric]}</span>
            </span>

            {/* Metric Switcher */}
            <div className="flex items-center bg-slate-900 p-1 rounded-lg border border-slate-800 text-xs">
              {(['nodes_expanded', 'execution_time_ms', 'path_cost', 'path_distance_m'] as const).map((m) => (
                <button
                  key={m}
                  onClick={() => setActiveChartMetric(m)}
                  className={`px-2.5 py-1 rounded text-[11px] font-semibold transition-all ${
                    activeChartMetric === m ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'
                  }`}
                >
                  {m === 'nodes_expanded' ? 'Nodes' : m === 'execution_time_ms' ? 'Time (ms)' : m === 'path_cost' ? 'Cost' : 'Distance'}
                </button>
              ))}
            </div>
          </div>

          {/* Bar Chart Representation */}
          <div className="space-y-3 pt-2">
            {results.map((r) => {
              const val = (r as any)[activeChartMetric] || 0;
              const pct = Math.max(4, Math.min(100, Math.round((val / maxMetricValue) * 100)));

              return (
                <div key={r.algorithm} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-200">{r.name}</span>
                    <span className="font-mono text-slate-400">
                      {typeof val === 'number' ? (val < 10 ? val.toFixed(2) : Math.round(val).toLocaleString()) : val}
                    </span>
                  </div>
                  <div className="w-full bg-slate-900 rounded-full h-3 overflow-hidden border border-slate-800/60">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${
                        activeChartMetric === 'nodes_expanded'
                          ? 'bg-gradient-to-r from-emerald-500 to-teal-400'
                          : activeChartMetric === 'execution_time_ms'
                          ? 'bg-gradient-to-r from-cyan-500 to-blue-500'
                          : 'bg-gradient-to-r from-amber-500 to-orange-500'
                      }`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Academic Analysis Footnote */}
      <div className="p-3.5 bg-blue-950/20 border border-blue-500/20 rounded-xl text-[11px] text-slate-300 space-y-1">
        <p className="font-semibold text-blue-300 flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5 text-blue-400" />
          Academic Takeaway on Search Behavior
        </p>
        <p>
          • <strong>BFS</strong> minimizes edge count (intersection hops), but frequently fails cost optimality on road networks where road segment lengths vary significantly.
        </p>
        <p>
          • <strong>UCS (Dijkstra)</strong> guarantees absolute mathematical cost optimality by expanding strictly in order of cumulative path cost \(g(n)\).
        </p>
        <p>
          • <strong>A* Search</strong> matches UCS in cost optimality while requiring a fraction of the search effort (fewer node expansions) due to Euclidean lower-bound heuristic guidance.
        </p>
      </div>
    </div>
  );
};
