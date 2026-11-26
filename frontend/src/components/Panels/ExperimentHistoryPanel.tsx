import React, { useEffect, useState } from 'react';
import { useVisualizerStore } from '../../stores/visualizerStore';
import { getExperimentsCSVUrl } from '../../services/api';
import {
  Database,
  Download,
  Trash2,
  Save,
  GitCompare,
  AlertTriangle
} from 'lucide-react';

export const ExperimentHistoryPanel: React.FC = () => {
  const {
    result,
    source,
    destination,
    selectedAlgorithm,
    savedExperiments,
    isLoadingExperiments,
    experimentsError,
    comparedExperimentsResult,
    loadSavedExperiments,
    saveCurrentAsExperiment,
    deleteSavedExperiment,
    clearAllSavedExperiments,
    compareTwoExperiments,
    setComparisonFromActiveAndBaseline
  } = useVisualizerStore();

  const [expName, setExpName] = useState<string>('');
  const [expNotes, setExpNotes] = useState<string>('');
  const [selectedForCompare, setSelectedForCompare] = useState<number[]>([]);

  useEffect(() => {
    loadSavedExperiments();
  }, [loadSavedExperiments]);

  const handleSaveCurrent = async () => {
    await saveCurrentAsExperiment(expName || undefined, expNotes || undefined);
    setExpName('');
    setExpNotes('');
  };

  const handleToggleCompare = (id: number) => {
    if (selectedForCompare.includes(id)) {
      setSelectedForCompare(selectedForCompare.filter((x) => x !== id));
    } else {
      if (selectedForCompare.length >= 2) {
        setSelectedForCompare([selectedForCompare[1], id]);
      } else {
        setSelectedForCompare([...selectedForCompare, id]);
      }
    }
  };

  const handleRunComparison = () => {
    if (selectedForCompare.length === 2) {
      compareTwoExperiments(selectedForCompare[0], selectedForCompare[1]);
    }
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-xl space-y-6">
      {/* Header Banner */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div className="flex items-center space-x-3">
          <div className="p-2.5 bg-emerald-500/10 border border-emerald-500/20 rounded-xl text-emerald-400">
            <Database className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              Experiment Persistence & SQLite Data Hub
              <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                data/experiments.db
              </span>
            </h3>
            <p className="text-xs text-slate-400">
              Persist algorithm runs, compare historical executions side-by-side, and export complete telemetry to CSV.
            </p>
          </div>
        </div>

        {/* Global Action Buttons */}
        <div className="flex items-center gap-2.5">
          <a
            href={getExperimentsCSVUrl()}
            download="dhaka_ai_experiments.csv"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-xl text-xs font-semibold transition-all shadow"
          >
            <Download className="w-3.5 h-3.5 text-emerald-400" />
            Export CSV
          </a>

          {savedExperiments.length > 0 && (
            <button
              onClick={clearAllSavedExperiments}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-red-950/40 hover:bg-red-900/60 text-red-300 border border-red-500/30 rounded-xl text-xs font-semibold transition-all"
            >
              <Trash2 className="w-3.5 h-3.5 text-red-400" />
              Clear All
            </button>
          )}
        </div>
      </div>

      {/* Save Current Run Form */}
      <div className="p-4 bg-slate-950/60 border border-slate-800 rounded-xl space-y-3">
        <div className="flex items-center justify-between">
          <label className="text-xs font-bold text-white flex items-center gap-1.5">
            <Save className="w-3.5 h-3.5 text-emerald-400" />
            Persist Current Algorithm Search Run
          </label>
          {result && (
            <span className="text-[11px] font-mono text-emerald-400 bg-emerald-950/50 px-2 py-0.5 rounded border border-emerald-500/20">
              Active: {selectedAlgorithm} ({result.total_distance_meters.toFixed(0)}m, {result.metrics.nodes_expanded} nodes)
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
          <input
            type="text"
            placeholder="Experiment Name (e.g. A* Dhanmondi Lake to Sobhanbagh)"
            value={expName}
            onChange={(e) => setExpName(e.target.value)}
            className="md:col-span-5 bg-slate-900 border border-slate-700/80 rounded-lg px-3 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
          />
          <input
            type="text"
            placeholder="Optional Notes / Environmental Context"
            value={expNotes}
            onChange={(e) => setExpNotes(e.target.value)}
            className="md:col-span-5 bg-slate-900 border border-slate-700/80 rounded-lg px-3 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
          />
          <button
            onClick={handleSaveCurrent}
            disabled={isLoadingExperiments || !result || !source || !destination}
            className="md:col-span-2 py-2 bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white rounded-lg text-xs font-bold transition-all shadow flex items-center justify-center gap-1.5"
          >
            <Save className="w-3.5 h-3.5" />
            Save Run
          </button>
        </div>
      </div>

      {/* Errors */}
      {experimentsError && (
        <div className="p-3 bg-red-950/40 border border-red-500/30 rounded-xl text-red-300 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0 text-red-400" />
          <span>{experimentsError}</span>
        </div>
      )}

      {/* Side-by-Side Comparison Box */}
      {comparedExperimentsResult && (
        <div className="p-4 bg-slate-950 border border-cyan-500/40 rounded-xl space-y-3 relative">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-cyan-300 flex items-center gap-1.5">
              <GitCompare className="w-4 h-4 text-cyan-400" />
              Side-by-Side Experiment Comparison: #{comparedExperimentsResult.experiment_a.id} vs #{comparedExperimentsResult.experiment_b.id}
            </span>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
            <div className="p-2.5 bg-slate-900 rounded-lg border border-slate-800">
              <span className="text-[10px] text-slate-400">Δ Nodes Expanded:</span>
              <p className="font-mono font-bold text-amber-300 text-sm">
                {comparedExperimentsResult.delta_nodes_expanded >= 0 ? `+${comparedExperimentsResult.delta_nodes_expanded}` : comparedExperimentsResult.delta_nodes_expanded}
              </p>
            </div>
            <div className="p-2.5 bg-slate-900 rounded-lg border border-slate-800">
              <span className="text-[10px] text-slate-400">Δ Execution Time:</span>
              <p className="font-mono font-bold text-cyan-300 text-sm">
                {comparedExperimentsResult.delta_execution_time_ms >= 0 ? `+${comparedExperimentsResult.delta_execution_time_ms}` : comparedExperimentsResult.delta_execution_time_ms} ms
              </p>
            </div>
            <div className="p-2.5 bg-slate-900 rounded-lg border border-slate-800">
              <span className="text-[10px] text-slate-400">Δ Path Distance:</span>
              <p className="font-mono font-bold text-emerald-300 text-sm">
                {comparedExperimentsResult.delta_path_distance_m >= 0 ? `+${comparedExperimentsResult.delta_path_distance_m}` : comparedExperimentsResult.delta_path_distance_m} m
              </p>
            </div>
            <div className="p-2.5 bg-slate-900 rounded-lg border border-slate-800">
              <span className="text-[10px] text-slate-400">Δ Path Cost:</span>
              <p className="font-mono font-bold text-white text-sm">
                {comparedExperimentsResult.delta_path_cost >= 0 ? `+${comparedExperimentsResult.delta_path_cost}` : comparedExperimentsResult.delta_path_cost}
              </p>
            </div>
          </div>

          <p className="text-xs text-slate-200 bg-slate-900/60 p-2.5 rounded-lg border border-slate-800">
            <strong>Comparative Verdict:</strong> {comparedExperimentsResult.summary_verdict}
          </p>
        </div>
      )}

      {/* Selected for Comparison Floating Bar */}
      {selectedForCompare.length > 0 && (
        <div className="p-3 bg-blue-950/60 border border-blue-500/40 rounded-xl flex items-center justify-between text-xs">
          <span className="text-blue-200">
            <strong>{selectedForCompare.length} of 2</strong> experiments selected for diff (#{selectedForCompare.join(', #')})
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={handleRunComparison}
              disabled={selectedForCompare.length !== 2}
              className="px-3 py-1 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white rounded-lg font-bold"
            >
              Compare Selected
            </button>
            <button
              onClick={() => setSelectedForCompare([])}
              className="text-slate-400 hover:text-white"
            >
              Clear
            </button>
          </div>
        </div>
      )}

      {/* Saved Experiments Table */}
      <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950/60">
        <table className="w-full text-left text-xs border-collapse">
          <thead>
            <tr className="border-b border-slate-800 bg-slate-900/80 text-slate-300 font-semibold">
              <th className="p-3">Select</th>
              <th className="p-3">ID</th>
              <th className="p-3">Timestamp</th>
              <th className="p-3">Algorithm</th>
              <th className="p-3">Endpoints</th>
              <th className="p-3">Objective</th>
              <th className="p-3">Nodes Expanded</th>
              <th className="p-3">Time</th>
              <th className="p-3">Distance</th>
              <th className="p-3">Cost</th>
              <th className="p-3">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {savedExperiments.length === 0 ? (
              <tr>
                <td colSpan={11} className="p-4 text-center text-slate-500">
                  No saved experiments in database. Run an algorithm and click 'Save Run' to persist your experiments.
                </td>
              </tr>
            ) : (
              savedExperiments.map((exp) => {
                const isSelected = selectedForCompare.includes(exp.id);
                return (
                  <tr key={exp.id} className={`hover:bg-slate-900/40 transition-colors ${
                    isSelected ? 'bg-blue-600/10' : ''
                  }`}>
                    <td className="p-3">
                      <input
                        type="checkbox"
                        checked={isSelected}
                        onChange={() => handleToggleCompare(exp.id)}
                        className="rounded border-slate-700 bg-slate-900 text-blue-600"
                      />
                    </td>
                    <td className="p-3 font-mono font-bold text-slate-400">#{exp.id}</td>
                    <td className="p-3 font-mono text-slate-400 text-[11px]">
                      {new Date(exp.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                    </td>
                    <td className="p-3 font-bold text-white">
                      <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700 text-slate-200">
                        {exp.algorithm}
                      </span>
                    </td>
                    <td className="p-3 font-mono text-slate-300 text-[11px]">
                      #{exp.source_node} → #{exp.destination_node}
                    </td>
                    <td className="p-3 font-mono text-slate-400">{exp.cost_objective}</td>
                    <td className="p-3 font-mono text-emerald-400 font-bold">{exp.nodes_expanded.toLocaleString()}</td>
                    <td className="p-3 font-mono text-cyan-400">{exp.execution_time_ms.toFixed(1)} ms</td>
                    <td className="p-3 font-mono text-blue-400">{exp.path_distance_m.toFixed(0)} m</td>
                    <td className="p-3 font-mono text-amber-300 font-bold">{exp.path_cost.toFixed(1)}</td>
                    <td className="p-3">
                      <div className="flex items-center gap-2">
                        {result?.edge_path && result.edge_path.length > 0 && (
                          <button
                            onClick={() => setComparisonFromActiveAndBaseline(exp)}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded bg-cyan-950/60 hover:bg-cyan-900/70 text-cyan-300 border border-cyan-500/30 text-[10px] font-semibold transition-colors"
                            title="Overlay active route vs this saved baseline on the map"
                          >
                            <GitCompare className="w-3 h-3" />
                            Map Overlay
                          </button>
                        )}
                        <button
                          onClick={() => deleteSavedExperiment(exp.id)}
                          className="p-1 hover:text-red-400 text-slate-500 transition-colors"
                          title="Delete Experiment"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
