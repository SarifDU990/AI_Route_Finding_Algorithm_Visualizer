import React from 'react';
import { useVisualizerStore } from './stores/visualizerStore';
import { HealthStatusCard } from './components/HealthStatusCard';
import { RoadNetworkMap } from './components/Map/RoadNetworkMap';
import { CytoscapeGraphView } from './components/Graph/CytoscapeGraphView';
import { VisualizerSidebar } from './components/Sidebar/VisualizerSidebar';
import { AlgorithmComparisonPanel } from './components/Panels/AlgorithmComparisonPanel';
import { ExperimentHistoryPanel } from './components/Panels/ExperimentHistoryPanel';
import { AcademicHandbookPanel } from './components/Panels/AcademicHandbookPanel';
import {
  Navigation,
  Compass,
  Map as MapIcon,
  Share2,
  Columns,
  LayoutDashboard,
  BarChart3,
  Database,
  GraduationCap
} from 'lucide-react';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = React.useState<
    'visualizer' | 'comparison' | 'experiments' | 'handbook' | 'diagnostics'
  >('visualizer');
  const { layoutMode, setLayoutMode } = useVisualizerStore();

  return (
    <div
      className={`min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans selection:bg-blue-600 selection:text-white ${
        activeTab === 'visualizer' ? 'lg:h-screen lg:overflow-hidden' : ''
      }`}
    >
      {/* Top Main Navigation Bar */}
      <header className="border-b border-slate-800/80 bg-slate-900/70 backdrop-blur-md sticky top-0 z-50 shrink-0">
        <div className="max-w-[1920px] mx-auto px-4 sm:px-6 h-14 flex items-center justify-between gap-4">
          {/* Logo & Academic Attribution */}
          <div className="flex items-center space-x-3 shrink-0">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-500 flex items-center justify-center shadow-lg shadow-blue-500/20">
              <Navigation className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-sm sm:text-base font-bold text-white tracking-tight flex items-center gap-2">
                Dhaka AI Route Finding & Algorithm Visualizer
                <span className="hidden sm:inline-flex text-[11px] font-mono px-2 py-0.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">
                  CSE 4101/4111 AI
                </span>
              </h1>
              <p className="text-[11px] text-slate-400">Department of Computer Science & Engineering, University of Dhaka</p>
            </div>
          </div>

          {/* Right Header Navigation & Layout Controls */}
          <div className="flex items-center space-x-3">
            {/* Tab Switcher */}
            <div className="flex items-center bg-slate-950 p-1 rounded-xl border border-slate-800 flex-wrap">
              <button
                onClick={() => setActiveTab('visualizer')}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                  activeTab === 'visualizer'
                    ? 'bg-blue-600 text-white shadow-md shadow-blue-600/30'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <Compass className="w-3.5 h-3.5" />
                Algorithm Studio
              </button>
              <button
                onClick={() => setActiveTab('comparison')}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                  activeTab === 'comparison'
                    ? 'bg-blue-600 text-white shadow-md shadow-blue-600/30'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <BarChart3 className="w-3.5 h-3.5" />
                Comparison Studio
              </button>
              <button
                onClick={() => setActiveTab('experiments')}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                  activeTab === 'experiments'
                    ? 'bg-blue-600 text-white shadow-md shadow-blue-600/30'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <Database className="w-3.5 h-3.5" />
                Experiment Log
              </button>
              <button
                onClick={() => setActiveTab('handbook')}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                  activeTab === 'handbook'
                    ? 'bg-blue-600 text-white shadow-md shadow-blue-600/30'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <GraduationCap className="w-3.5 h-3.5" />
                Handbook
              </button>
              <button
                onClick={() => setActiveTab('diagnostics')}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                  activeTab === 'diagnostics'
                    ? 'bg-blue-600 text-white shadow-md shadow-blue-600/30'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <LayoutDashboard className="w-3.5 h-3.5" />
                Health
              </button>
            </div>

            {/* Layout Mode Selector (when on visualizer tab) */}
            {activeTab === 'visualizer' && (
              <div className="hidden lg:flex items-center bg-slate-950 p-1 rounded-xl border border-slate-800">
                <button
                  onClick={() => setLayoutMode('SPLIT')}
                  className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                    layoutMode === 'SPLIT' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-slate-200'
                  }`}
                  title="Dual Synchronized View: Leaflet Map + Cytoscape Graph"
                >
                  <Columns className="w-3.5 h-3.5" />
                  Split View
                </button>
                <button
                  onClick={() => setLayoutMode('MAP_ONLY')}
                  className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                    layoutMode === 'MAP_ONLY' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-slate-200'
                  }`}
                  title="Real-World Leaflet Map View Only"
                >
                  <MapIcon className="w-3.5 h-3.5" />
                  Map Only
                </button>
                <button
                  onClick={() => setLayoutMode('GRAPH_ONLY')}
                  className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                    layoutMode === 'GRAPH_ONLY' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-slate-200'
                  }`}
                  title="Abstract Cytoscape Directed Graph View Only"
                >
                  <Share2 className="w-3.5 h-3.5" />
                  Graph Only
                </button>
              </div>
            )}

            <span className="hidden xl:inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
              Phase 8: Academic Evaluation & Full Integration
            </span>
          </div>
        </div>
      </header>

      {/* Main Content Workspace */}
      <main
        className={`flex-1 w-full ${
          activeTab === 'visualizer'
            ? 'px-3 py-3 max-w-[1920px] mx-auto flex flex-col min-h-0'
            : 'max-w-[1720px] mx-auto px-4 sm:px-6 lg:px-8 py-5'
        }`}
      >
        {activeTab === 'visualizer' ? (
          <div className="flex flex-col lg:flex-row gap-3 items-stretch w-full flex-1 min-h-0">
            {/* Left Dedicated Control Sidebar */}
            <VisualizerSidebar />

            {/* Right Synchronized Visualization Viewports */}
            <div className="flex-1 min-w-0 min-h-0 w-full flex flex-col">
              {layoutMode === 'SPLIT' && (
                <div className="grid grid-cols-1 xl:grid-cols-2 gap-3 flex-1 min-h-0">
                  <RoadNetworkMap />
                  <CytoscapeGraphView />
                </div>
              )}

              {layoutMode === 'MAP_ONLY' && (
                <div className="flex-1 min-h-0 w-full">
                  <RoadNetworkMap />
                </div>
              )}

              {layoutMode === 'GRAPH_ONLY' && (
                <div className="flex-1 min-h-0 w-full">
                  <CytoscapeGraphView />
                </div>
              )}
            </div>
          </div>
        ) : activeTab === 'comparison' ? (
          <div className="space-y-6">
            <AlgorithmComparisonPanel />
          </div>
        ) : activeTab === 'experiments' ? (
          <div className="space-y-6">
            <ExperimentHistoryPanel />
          </div>
        ) : activeTab === 'handbook' ? (
          <div className="space-y-6">
            <AcademicHandbookPanel />
          </div>
        ) : (
          <div className="space-y-6">
            <div>
              <h2 className="text-xl font-bold text-white">System Diagnostics & API Gateway</h2>
              <p className="text-xs text-slate-400">Inspect backend health, OSMnx cache status and endpoints</p>
            </div>
            <HealthStatusCard />
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-900 bg-slate-950 py-2 px-6 text-center text-[11px] text-slate-500 shrink-0">
        AI-Powered Intelligent Route Finding & Search Algorithm Comparative Visualization System • CSE 4101/4111 AI Lab • Department of Computer Science & Engineering, University of Dhaka
      </footer>
    </div>
  );
};
export default App;
