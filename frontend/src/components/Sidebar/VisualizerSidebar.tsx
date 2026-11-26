import React, { useState, useEffect, useRef, useMemo } from 'react';
import { useVisualizerStore } from '../../stores/visualizerStore';
import { getNodeRoadName } from '../../utils/roadLabels';
import {
  AlgorithmType,
  OptimizationObjective,
  TrafficLevel,
  EdgeProperties
} from '../../types';
import {
  ChevronLeft,
  ChevronRight,
  Play,
  Pause,
  SkipBack,
  SkipForward,
  RotateCcw,
  Sparkles,
  Navigation,
  Flag,
  Sliders,
  Layers,
  Clock,
  Compass,
  AlertCircle,
  X,
  ShieldAlert,
  Lock,
  Unlock,
  MousePointerClick,
  Activity,
  Info,
  ChevronDown,
  ChevronUp,
  CloudRain
} from 'lucide-react';

export const VisualizerSidebar: React.FC = () => {
  const {
    // Waypoints & Config
    source,
    destination,
    selectionMode,
    selectedAlgorithm,
    selectedObjective,
    weightedAStarWeight,
    idsMaxDepth,
    isExecuting,
    executionError,
    setSelectionMode,
    setSelectedAlgorithm,
    setSelectedObjective,
    setWeightedAStarWeight,
    setIdsMaxDepth,
    runSearch,
    clearAll,

    // Playback
    result,
    isPlaying,
    currentStepIndex,
    playbackSpeed,
    play,
    pause,
    stepForward,
    stepBackward,
    jumpToStep,
    resetPlayback,
    setPlaybackSpeed,

    // Environmental / Scenarios
    scenarioState,
    scenarioPresets,
    selectedEdgeIds,
    trafficLevelToApply,
    bothDirectionsClosure,
    isLoadingScenario,
    scenarioError,
    applyTraffic,
    applyClosure,
    resetScenario,
    applyPresetScenario,
    clearSelectedEdges,
    setTrafficLevelToApply,
    setBothDirectionsClosure,

    // Underlying Graph GeoJSON for street names
    geojsonData,

    // Derived telemetry
    discoveredNodeIds,
    expandedNodeIds,
    currentEvent
  } = useVisualizerStore();

  // Collapsible Sidebar State
  const [isCollapsed, setIsCollapsed] = useState<boolean>(false);
  const [showRawEdgeIds, setShowRawEdgeIds] = useState<boolean>(false);

  // Edge metadata lookup for traversed street names & lengths
  const edgeMetadataMap = useMemo(() => {
    const map = new Map<string, EdgeProperties>();
    if (!geojsonData?.features) return map;
    geojsonData.features.forEach((f) => {
      if (f?.properties?.id) {
        map.set(f.properties.id, f.properties);
      }
    });
    return map;
  }, [geojsonData]);

  const sourceRoadName = useMemo(
    () => (source ? getNodeRoadName(geojsonData, source.snappedNodeId) : ''),
    [geojsonData, source]
  );

  const destinationRoadName = useMemo(
    () => (destination ? getNodeRoadName(geojsonData, destination.snappedNodeId) : ''),
    [geojsonData, destination]
  );

  // Build step-by-step street summary and raw segment list for the active solution route
  const routeDetails = useMemo(() => {
    if (!result?.solution_found || !result.edge_path?.length) {
      return { groupedStreets: [], rawSegments: [] };
    }

    const rawSegments = result.edge_path.map((edgeId, idx) => {
      const props = edgeMetadataMap.get(edgeId);
      const u = props?.u ?? result.node_path[idx];
      const v = props?.v ?? result.node_path[idx + 1];
      return {
        step: idx + 1,
        edgeId,
        u,
        v,
        name: props?.name || 'Unnamed Road',
        roadType: props?.road_type || 'road',
        length: props?.length ?? 0,
        oneway: props?.oneway ?? false
      };
    });

    const groupedStreets: {
      step: number;
      name: string;
      roadType: string;
      segmentCount: number;
      lengthMeters: number;
    }[] = [];

    rawSegments.forEach((seg) => {
      const last = groupedStreets[groupedStreets.length - 1];
      if (last && last.name === seg.name) {
        last.segmentCount += 1;
        last.lengthMeters += seg.length;
      } else {
        groupedStreets.push({
          step: groupedStreets.length + 1,
          name: seg.name,
          roadType: seg.roadType,
          segmentCount: 1,
          lengthMeters: seg.length
        });
      }
    });

    return { groupedStreets, rawSegments };
  }, [result, edgeMetadataMap]);

  // Accordion Sections State
  const [openSections, setOpenSections] = useState<{
    waypointsAndSearch: boolean;
    playback: boolean;
    environment: boolean;
    telemetry: boolean;
  }>({
    waypointsAndSearch: true,
    playback: true,
    environment: false,
    telemetry: true
  });

  const toggleSection = (section: keyof typeof openSections) => {
    setOpenSections((prev) => ({ ...prev, [section]: !prev[section] }));
  };

  // Environment state local variables
  const [selectedPresetId, setSelectedPresetId] = useState<string>('preset_moderate');

  const activePreset = scenarioState?.active_preset;
  const version = scenarioState?.version ?? 0;
  const modifiedCount = scenarioState?.modified_edges_count ?? 0;
  const blockedCount = scenarioState?.blocked_edges_count ?? 0;

  // Auto-expand playback & telemetry when search completes
  useEffect(() => {
    if (result && result.events && result.events.length > 0) {
      setOpenSections((prev) => ({
        ...prev,
        playback: true,
        telemetry: true
      }));
    }
  }, [result]);

  // Playback timer loop
  const timerRef = useRef<number | null>(null);
  const totalSteps = result?.events?.length || 0;
  const hasEvents = totalSteps > 0;
  const isFinished = currentStepIndex >= totalSteps - 1;
  const progressPercent = hasEvents && currentStepIndex >= 0
    ? Math.round(((currentStepIndex + 1) / totalSteps) * 100)
    : 0;

  useEffect(() => {
    if (isPlaying && hasEvents && !isFinished) {
      let stepsPerTick = 1;
      let delay = 200;

      if (playbackSpeed === 1) {
        stepsPerTick = 1;
        delay = 200;
      } else if (playbackSpeed === 2) {
        stepsPerTick = 1;
        delay = 100;
      } else if (playbackSpeed === 5) {
        stepsPerTick = 2;
        delay = 50;
      } else if (playbackSpeed === 10) {
        stepsPerTick = 4;
        delay = 40;
      } else if (playbackSpeed === 25) {
        stepsPerTick = 12;
        delay = 35;
      } else if (playbackSpeed === 50) {
        stepsPerTick = 25;
        delay = 30;
      } else {
        stepsPerTick = Math.max(1, Math.round(playbackSpeed / 2));
        delay = 40;
      }

      timerRef.current = window.setInterval(() => {
        stepForward(stepsPerTick);
      }, delay);
    } else {
      if (timerRef.current !== null) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
    }

    return () => {
      if (timerRef.current !== null) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
    };
  }, [isPlaying, hasEvents, isFinished, playbackSpeed, stepForward]);

  // Metadata options
  const algorithms: { id: AlgorithmType; name: string; tag: string }[] = [
    { id: 'BFS', name: 'Breadth-First Search (BFS)', tag: 'Hop-Optimal' },
    { id: 'DFS', name: 'Depth-First Search (DFS)', tag: 'Uninformed' },
    { id: 'UCS', name: 'Uniform Cost Search (UCS)', tag: 'Cost-Optimal' },
    { id: 'IDS', name: 'Iterative Deepening (IDS)', tag: 'Hop-Optimal' },
    { id: 'ASTAR', name: 'A* Search', tag: 'Cost-Optimal' },
    { id: 'WEIGHTED_ASTAR', name: 'Weighted A* Search', tag: 'Bounded Sub-Optimal' }
  ];

  const objectives: { id: OptimizationObjective; name: string; icon: any }[] = [
    { id: 'DISTANCE', name: 'Distance (Meters)', icon: Compass },
    { id: 'TIME', name: 'Travel Time (Seconds)', icon: Clock },
    { id: 'GENERALIZED', name: 'Generalized Cost', icon: Layers }
  ];

  const trafficLevels: { level: TrafficLevel; label: string; mult: string; color: string; bg: string; border: string }[] = [
    { level: 'FREE_FLOW', label: 'Free Flow', mult: '1.0x', color: 'text-emerald-400', bg: 'bg-emerald-950/40', border: 'border-emerald-500/30' },
    { level: 'MODERATE', label: 'Moderate', mult: '1.5x', color: 'text-amber-400', bg: 'bg-amber-950/40', border: 'border-amber-500/30' },
    { level: 'HEAVY', label: 'Heavy', mult: '2.5x', color: 'text-orange-400', bg: 'bg-orange-950/40', border: 'border-orange-500/30' },
    { level: 'SEVERE', label: 'Severe', mult: '4.0x', color: 'text-red-400', bg: 'bg-red-950/40', border: 'border-red-500/30' }
  ];

  const speedOptions = [1, 2, 5, 10, 25, 50];

  // Theoretical explanations for currently selected algorithm
  const explanations: Record<string, { desc: string; structure: string; optimality: string; formula: string }> = {
    BFS: {
      desc: 'Explores road intersections level by level using a FIFO queue. It systematically examines all 1-hop roads before 2-hop roads.',
      structure: 'Queue (FIFO)',
      optimality: 'Hop-Optimal: Guarantees shortest path in number of road segments.',
      formula: 'Order: insertion sequence (level-by-level)'
    },
    DFS: {
      desc: 'Explores deep into road corridors before backtracking using a LIFO stack with visited node detection.',
      structure: 'Stack (LIFO)',
      optimality: 'Not Guaranteed: Path quality is arbitrary; deep search on cycles.',
      formula: 'Order: depth-first branch traversal'
    },
    UCS: {
      desc: 'Dijkstra uniform cost expansion ordered strictly by cumulative path cost g(n) using a min-priority queue.',
      structure: 'Min-Priority Queue by g(n)',
      optimality: 'Cost-Optimal: Mathematically guarantees lowest cumulative path cost.',
      formula: 'Evaluation: f(n) = g(n)'
    },
    IDS: {
      desc: 'Repeated Depth-Limited Searches with incrementally increasing depth limits (0, 1, 2, ...).',
      structure: 'Recursive LIFO Stack with depth bound L',
      optimality: 'Hop-Optimal: Combines linear space O(b·d) with hop-optimality.',
      formula: 'DLS depth limit: L = 0, 1, 2, ...'
    },
    ASTAR: {
      desc: 'A* evaluates nodes using f(n) = g(n) + h(n), combining known path cost with admissible Haversine lower bound.',
      structure: 'Min-Priority Queue by f(n) = g(n) + h(n)',
      optimality: 'Cost-Optimal: Admissible straight-line heuristic guarantees optimal route.',
      formula: 'Evaluation: f(n) = g(n) + h(n)'
    },
    WEIGHTED_ASTAR: {
      desc: `Weighted A* inflates heuristic by w = ${weightedAStarWeight.toFixed(1)}: f_w(n) = g(n) + w·h(n) for faster convergence.`,
      structure: `Min-Priority Queue by f_w(n) = g(n) + ${weightedAStarWeight.toFixed(1)}·h(n)`,
      optimality: `Bounded Sub-Optimal: Route cost C <= ${weightedAStarWeight.toFixed(1)} × C* (at most ${Math.round((weightedAStarWeight - 1) * 100)}% over optimal).`,
      formula: `Evaluation: f_w(n) = g(n) + ${weightedAStarWeight.toFixed(1)} × h(n)`
    }
  };

  const currentTheory = explanations[selectedAlgorithm] || explanations.ASTAR;

  // Handlers
  const handleApplyPreset = () => {
    if (selectedPresetId) {
      applyPresetScenario(selectedPresetId);
    }
  };

  const handleApplyTraffic = () => {
    applyTraffic(
      undefined,
      trafficLevelToApply,
      undefined
    );
  };

  const handleBlockEdges = () => {
    applyClosure([], true, bothDirectionsClosure);
  };

  const handleUnblockEdges = () => {
    applyClosure([], false, bothDirectionsClosure);
  };

  const toggleRoadSelectMode = () => {
    if (selectionMode === 'ROAD_SELECT') {
      setSelectionMode('NONE');
    } else {
      setSelectionMode('ROAD_SELECT');
    }
  };

  // If collapsed, display a sleek vertical rail
  if (isCollapsed) {
    return (
      <aside
        data-testid="visualizer-sidebar-collapsed"
        className="w-full lg:w-14 shrink-0 bg-slate-900/95 backdrop-blur-md border border-slate-800 rounded-2xl flex lg:flex-col items-center justify-between lg:justify-start py-2.5 lg:py-4 px-3 lg:px-0 lg:space-y-4 shadow-2xl transition-all duration-300 select-none lg:h-full"
      >
        <button
          onClick={() => setIsCollapsed(false)}
          className="p-2.5 rounded-xl bg-blue-600/20 text-blue-400 hover:bg-blue-600 hover:text-white transition-all shadow-md"
          title="Expand Control Sidebar"
          aria-label="Expand Control Sidebar"
        >
          <ChevronRight className="w-5 h-5" />
        </button>

        <div className="w-8 h-[1px] bg-slate-800" />

        <button
          onClick={() => {
            setIsCollapsed(false);
            setOpenSections((p) => ({ ...p, waypointsAndSearch: true }));
          }}
          className={`p-2.5 rounded-xl transition-all ${
            selectionMode === 'SOURCE' || selectionMode === 'DESTINATION'
              ? 'bg-blue-600 text-white'
              : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
          }`}
          title="Waypoints & Search Engine"
        >
          <Compass className="w-4 h-4" />
        </button>

        <button
          onClick={() => {
            setIsCollapsed(false);
            setOpenSections((p) => ({ ...p, playback: true }));
          }}
          className={`p-2.5 rounded-xl transition-all ${
            isPlaying ? 'bg-amber-600 text-white animate-pulse' : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
          }`}
          title="Playback Controls"
        >
          <Play className="w-4 h-4" />
        </button>

        <button
          onClick={() => {
            setIsCollapsed(false);
            setOpenSections((p) => ({ ...p, environment: true }));
          }}
          className={`p-2.5 rounded-xl transition-all ${
            blockedCount > 0 || modifiedCount > 0
              ? 'bg-red-600/20 text-red-400 border border-red-500/30'
              : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
          }`}
          title="Traffic & Environmental Constraints"
        >
          <ShieldAlert className="w-4 h-4" />
        </button>

        <button
          onClick={() => {
            setIsCollapsed(false);
            setOpenSections((p) => ({ ...p, telemetry: true }));
          }}
          className="p-2.5 rounded-xl text-slate-400 hover:bg-slate-800 hover:text-slate-200 transition-all"
          title="Telemetry & Live Metrics"
        >
          <Activity className="w-4 h-4" />
        </button>

        <div className="flex-1" />

        <button
          onClick={clearAll}
          className="p-2.5 rounded-xl text-slate-500 hover:text-slate-300 hover:bg-slate-800 transition-all"
          title="Reset All"
        >
          <RotateCcw className="w-4 h-4" />
        </button>
      </aside>
    );
  }

  return (
    <aside
      data-testid="visualizer-sidebar"
      className="w-full lg:w-[380px] xl:w-[400px] shrink-0 bg-slate-900/95 backdrop-blur-md border border-slate-800/90 rounded-2xl shadow-2xl flex flex-col overflow-hidden transition-all duration-300 max-h-[680px] lg:max-h-none lg:h-full min-h-0"
    >
      {/* 1. Sidebar Top Header */}
      <div className="px-4 py-3.5 border-b border-slate-800/80 bg-slate-950/60 flex items-center justify-between gap-3 shrink-0">
        <div className="flex items-center space-x-2.5">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-blue-600 to-indigo-600 flex items-center justify-center text-white shadow-md shadow-blue-500/20">
            <Sliders className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-xs sm:text-sm font-bold text-white flex items-center gap-1.5 tracking-tight">
              Control Studio
              <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-blue-500/10 text-blue-400 border border-blue-500/20">
                Phase 8
              </span>
            </h2>
            <p className="text-[11px] text-slate-400">Search, Constraints & Telemetry Rail</p>
          </div>
        </div>

        <div className="flex items-center space-x-1.5">
          <button
            onClick={clearAll}
            disabled={isExecuting}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 disabled:opacity-40 transition-all"
            title="Reset All Parameters & Results"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
          <button
            onClick={() => setIsCollapsed(true)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-all"
            title="Collapse Sidebar"
            aria-label="Collapse Sidebar"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* 2. Scrollable Body containing Collapsible Accordion Sections */}
      <div className="flex-1 overflow-y-auto px-3.5 py-3 space-y-3.5 custom-scrollbar">
        {/* Error Alert Banner */}
        {executionError && (
          <div className="p-3 bg-red-950/80 border border-red-700/80 rounded-xl text-red-200 text-xs flex items-center justify-between gap-2 shadow-lg">
            <div className="flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-red-400 shrink-0" />
              <span className="font-medium">{executionError}</span>
            </div>
            <button
              onClick={() => useVisualizerStore.setState({ executionError: null })}
              className="text-red-400 hover:text-white"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        )}

        {scenarioError && (
          <div className="p-3 bg-red-950/80 border border-red-700/80 rounded-xl text-red-200 text-xs flex items-center justify-between gap-2 shadow-lg">
            <div className="flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-red-400 shrink-0" />
              <span className="font-medium">{scenarioError}</span>
            </div>
            <button
              onClick={() => useVisualizerStore.setState({ scenarioError: null })}
              className="text-red-400 hover:text-white"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        )}

        {/* SECTION A: WAYPOINTS & ALGORITHM ENGINE */}
        <section className="bg-slate-950/70 border border-slate-800/80 rounded-xl overflow-hidden shadow-sm">
          <button
            type="button"
            onClick={() => toggleSection('waypointsAndSearch')}
            className="w-full px-3 py-2.5 bg-slate-900/60 hover:bg-slate-900/90 flex items-center justify-between text-left transition-colors border-b border-slate-800/50"
          >
            <span className="text-xs font-bold text-slate-200 flex items-center gap-2">
              <Compass className="w-3.5 h-3.5 text-blue-400" />
              Waypoints & Algorithm
            </span>
            <div className="flex items-center gap-2">
              {source && destination && (
                <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  Ready
                </span>
              )}
              {openSections.waypointsAndSearch ? (
                <ChevronUp className="w-3.5 h-3.5 text-slate-400" />
              ) : (
                <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
              )}
            </div>
          </button>

          {openSections.waypointsAndSearch && (
            <div className="p-3 space-y-3">
              {/* Waypoint Pickers Grid */}
              <div className="grid grid-cols-2 gap-2">
                {/* Source Picker */}
                <div className="space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Source</span>
                    {source && (
                      <button
                        onClick={() => useVisualizerStore.setState({ source: null })}
                        className="text-[10px] text-slate-400 hover:text-red-400"
                        title="Clear source"
                      >
                        <X className="w-3 h-3" />
                      </button>
                    )}
                  </div>
                  <button
                    onClick={() => setSelectionMode(selectionMode === 'SOURCE' ? 'NONE' : 'SOURCE')}
                    className={`w-full p-2 rounded-lg text-left transition-all border flex flex-col justify-between ${
                      selectionMode === 'SOURCE'
                        ? 'bg-blue-600 text-white border-blue-400 shadow-md shadow-blue-600/30'
                        : source
                        ? 'bg-blue-950/40 border-blue-500/40 text-blue-300'
                        : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center gap-1.5 font-semibold text-xs truncate">
                      <Navigation className="w-3.5 h-3.5 text-blue-400 shrink-0" />
                      <span className="truncate" title={sourceRoadName}>
                        {source ? sourceRoadName : 'Pick on Map'}
                      </span>
                    </div>
                    {source ? (
                      <span className="text-[10px] text-blue-300/80 font-mono mt-0.5 truncate">
                        #{source.snappedNodeId} · {source.nodeLat.toFixed(4)}, {source.nodeLon.toFixed(4)}
                      </span>
                    ) : (
                      <span className="text-[10px] text-slate-500 mt-0.5">Click to set start</span>
                    )}
                  </button>
                </div>

                {/* Destination Picker */}
                <div className="space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Destination</span>
                    {destination && (
                      <button
                        onClick={() => useVisualizerStore.setState({ destination: null })}
                        className="text-[10px] text-slate-400 hover:text-red-400"
                        title="Clear destination"
                      >
                        <X className="w-3 h-3" />
                      </button>
                    )}
                  </div>
                  <button
                    onClick={() => setSelectionMode(selectionMode === 'DESTINATION' ? 'NONE' : 'DESTINATION')}
                    className={`w-full p-2 rounded-lg text-left transition-all border flex flex-col justify-between ${
                      selectionMode === 'DESTINATION'
                        ? 'bg-red-600 text-white border-red-400 shadow-md shadow-red-600/30'
                        : destination
                        ? 'bg-red-950/40 border-red-500/40 text-red-300'
                        : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center gap-1.5 font-semibold text-xs truncate">
                      <Flag className="w-3.5 h-3.5 text-red-400 shrink-0" />
                      <span className="truncate" title={destinationRoadName}>
                        {destination ? destinationRoadName : 'Pick on Map'}
                      </span>
                    </div>
                    {destination ? (
                      <span className="text-[10px] text-red-300/80 font-mono mt-0.5 truncate">
                        #{destination.snappedNodeId} · {destination.nodeLat.toFixed(4)}, {destination.nodeLon.toFixed(4)}
                      </span>
                    ) : (
                      <span className="text-[10px] text-slate-500 mt-0.5">Click to set goal</span>
                    )}
                  </button>
                </div>
              </div>

              {/* Algorithm Selection */}
              <div className="space-y-1">
                <label className="text-[10px] font-bold uppercase tracking-wider text-slate-400 flex items-center justify-between">
                  <span>Search Algorithm</span>
                  <span className="text-blue-400 font-mono text-[9px]">First-Principles</span>
                </label>
                <select
                  value={selectedAlgorithm}
                  onChange={(e) => setSelectedAlgorithm(e.target.value as AlgorithmType)}
                  disabled={isExecuting}
                  className="w-full bg-slate-900 border border-slate-700/80 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-white focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-pointer"
                >
                  {algorithms.map((algo) => (
                    <option key={algo.id} value={algo.id}>
                      {algo.name} [{algo.tag}]
                    </option>
                  ))}
                </select>
              </div>

              {/* Cost Objective */}
              <div className="space-y-1">
                <label className="text-[10px] font-bold uppercase tracking-wider text-slate-400 flex items-center justify-between">
                  <span>Cost Objective</span>
                  <span className="text-emerald-400 font-mono text-[9px]">Edge Evaluation</span>
                </label>
                <select
                  value={selectedObjective}
                  onChange={(e) => setSelectedObjective(e.target.value as OptimizationObjective)}
                  disabled={isExecuting}
                  className="w-full bg-slate-900 border border-slate-700/80 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-white focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-pointer"
                >
                  {objectives.map((obj) => (
                    <option key={obj.id} value={obj.id}>
                      {obj.name}
                    </option>
                  ))}
                </select>
              </div>

              {/* Dynamic Parameter: Weighted A* or IDS */}
              {selectedAlgorithm === 'WEIGHTED_ASTAR' && (
                <div className="p-2.5 bg-amber-950/20 border border-amber-500/20 rounded-lg space-y-1.5">
                  <div className="flex items-center justify-between text-[10px] font-bold uppercase tracking-wider text-slate-300">
                    <span>Heuristic Weight (w)</span>
                    <span className="text-amber-400 font-mono font-bold text-xs">{weightedAStarWeight.toFixed(1)}x</span>
                  </div>
                  <input
                    type="range"
                    min="1.0"
                    max="3.0"
                    step="0.1"
                    value={weightedAStarWeight}
                    onChange={(e) => setWeightedAStarWeight(parseFloat(e.target.value))}
                    disabled={isExecuting}
                    className="w-full h-1.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-amber-500"
                  />
                  <div className="flex justify-between text-[9px] font-mono text-slate-400">
                    <span>1.0 (Optimal)</span>
                    <span>1.5</span>
                    <span>2.0</span>
                    <span>3.0 (Fast)</span>
                  </div>
                </div>
              )}

              {selectedAlgorithm === 'IDS' && (
                <div className="p-2.5 bg-purple-950/20 border border-purple-500/20 rounded-lg space-y-1.5">
                  <div className="flex items-center justify-between text-[10px] font-bold uppercase tracking-wider text-slate-300">
                    <span>Max Depth Bound</span>
                    <span className="text-purple-400 font-mono font-bold text-xs">{idsMaxDepth} hops</span>
                  </div>
                  <input
                    type="number"
                    min="5"
                    max="300"
                    step="5"
                    value={idsMaxDepth}
                    onChange={(e) => setIdsMaxDepth(parseInt(e.target.value) || 50)}
                    disabled={isExecuting}
                    className="w-full bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1 text-xs font-mono text-white focus:outline-none focus:ring-2 focus:ring-purple-500"
                  />
                </div>
              )}

              {/* Primary Run Button */}
              <button
                onClick={runSearch}
                disabled={isExecuting || !source || !destination}
                className={`w-full py-2.5 rounded-xl text-xs font-bold transition-all shadow-lg flex items-center justify-center gap-2 ${
                  isExecuting || !source || !destination
                    ? 'bg-slate-800 text-slate-500 cursor-not-allowed border border-slate-700/60'
                    : 'bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white shadow-blue-600/30 ring-1 ring-blue-400/50 hover:scale-[1.01]'
                }`}
              >
                <Sparkles className={`w-4 h-4 ${isExecuting ? 'animate-spin' : ''}`} />
                {isExecuting ? 'Computing Route...' : 'Run Algorithm'}
              </button>
            </div>
          )}
        </section>

        {/* SECTION B: PLAYBACK CONTROLLER */}
        <section className="bg-slate-950/70 border border-slate-800/80 rounded-xl overflow-hidden shadow-sm">
          <button
            type="button"
            onClick={() => toggleSection('playback')}
            className="w-full px-3 py-2.5 bg-slate-900/60 hover:bg-slate-900/90 flex items-center justify-between text-left transition-colors border-b border-slate-800/50"
          >
            <span className="text-xs font-bold text-slate-200 flex items-center gap-2">
              <Play className="w-3.5 h-3.5 text-emerald-400" />
              Playback & Traversal
            </span>
            <div className="flex items-center gap-2">
              {hasEvents && (
                <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-slate-800 text-slate-300">
                  {currentStepIndex + 1}/{totalSteps}
                </span>
              )}
              {openSections.playback ? (
                <ChevronUp className="w-3.5 h-3.5 text-slate-400" />
              ) : (
                <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
              )}
            </div>
          </button>

          {openSections.playback && (
            <div className="p-3 space-y-3">
              {/* Step Counter & Progress bar */}
              <div className="space-y-1.5">
                <div className="flex items-center justify-between text-[11px]">
                  <span className="text-slate-400">Step Progress:</span>
                  <span className="font-mono text-xs font-bold text-white">
                    {hasEvents ? `${currentStepIndex + 1} / ${totalSteps}` : '0 / 0'} ({progressPercent}%)
                  </span>
                </div>
                <div className="relative">
                  <input
                    type="range"
                    min={0}
                    max={Math.max(0, totalSteps - 1)}
                    value={currentStepIndex < 0 ? 0 : currentStepIndex}
                    onChange={(e) => jumpToStep(parseInt(e.target.value))}
                    disabled={!hasEvents}
                    className="w-full h-1.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-blue-500 disabled:opacity-40"
                  />
                </div>
              </div>

              {/* Transport Buttons */}
              <div className="grid grid-cols-4 gap-1.5">
                {/* Reset */}
                <button
                  onClick={resetPlayback}
                  disabled={!hasEvents || currentStepIndex <= 0}
                  className="py-1.5 px-2 rounded-lg bg-slate-900 border border-slate-800 hover:bg-slate-800 text-slate-300 hover:text-white disabled:opacity-40 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-1 text-xs"
                  title="Reset to Step 0"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                </button>

                {/* Step Back */}
                <button
                  onClick={stepBackward}
                  disabled={!hasEvents || currentStepIndex <= 0}
                  className="py-1.5 px-2 rounded-lg bg-slate-900 border border-slate-800 hover:bg-slate-800 text-slate-300 hover:text-white disabled:opacity-40 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-1 text-xs"
                  title="Step Backward"
                >
                  <SkipBack className="w-3.5 h-3.5" />
                </button>

                {/* Play / Pause */}
                <button
                  onClick={() => {
                    if (isPlaying) {
                      pause();
                    } else {
                      if (isFinished) {
                        jumpToStep(0);
                      }
                      play();
                    }
                  }}
                  disabled={!hasEvents}
                  className={`py-1.5 px-2 rounded-lg text-xs font-bold transition-all flex items-center justify-center gap-1 shadow-md ${
                    !hasEvents
                      ? 'bg-slate-900 border border-slate-800 text-slate-600 cursor-not-allowed'
                      : isPlaying
                      ? 'bg-amber-600 hover:bg-amber-500 text-white shadow-amber-600/30'
                      : 'bg-emerald-600 hover:bg-emerald-500 text-white shadow-emerald-600/30'
                  }`}
                  title={isPlaying ? 'Pause' : 'Play Traversal'}
                >
                  {isPlaying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                  <span>{isPlaying ? 'Pause' : 'Play'}</span>
                </button>

                {/* Step Forward */}
                <button
                  onClick={() => stepForward(1)}
                  disabled={!hasEvents || isFinished}
                  className="py-1.5 px-2 rounded-lg bg-slate-900 border border-slate-800 hover:bg-slate-800 text-slate-300 hover:text-white disabled:opacity-40 disabled:cursor-not-allowed transition-all flex items-center justify-center gap-1 text-xs"
                  title="Step Forward"
                >
                  <SkipForward className="w-3.5 h-3.5" />
                </button>
              </div>

              {/* Speed Pills */}
              <div className="flex items-center justify-between gap-1 pt-1 border-t border-slate-800/60">
                <span className="text-[10px] text-slate-400 font-bold uppercase">Speed:</span>
                <div className="flex items-center gap-1">
                  {speedOptions.map((speed) => (
                    <button
                      key={speed}
                      onClick={() => setPlaybackSpeed(speed)}
                      className={`px-2 py-0.5 rounded text-[10px] font-mono font-semibold transition-all ${
                        playbackSpeed === speed
                          ? 'bg-blue-600 text-white shadow-sm'
                          : 'bg-slate-900 text-slate-400 hover:text-slate-200 border border-slate-800'
                      }`}
                    >
                      {speed}x
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}
        </section>

        {/* SECTION C: ENVIRONMENTAL SIMULATION & CLOSURES */}
        <section className="bg-slate-950/70 border border-slate-800/80 rounded-xl overflow-hidden shadow-sm">
          <button
            type="button"
            onClick={() => toggleSection('environment')}
            className="w-full px-3 py-2.5 bg-slate-900/60 hover:bg-slate-900/90 flex items-center justify-between text-left transition-colors border-b border-slate-800/50"
          >
            <span className="text-xs font-bold text-slate-200 flex items-center gap-2">
              <ShieldAlert className="w-3.5 h-3.5 text-amber-400" />
              Traffic & Road Closures
            </span>
            <div className="flex items-center gap-2">
              <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-slate-800 text-cyan-400 border border-slate-700">
                v{version}
              </span>
              {openSections.environment ? (
                <ChevronUp className="w-3.5 h-3.5 text-slate-400" />
              ) : (
                <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
              )}
            </div>
          </button>

          {openSections.environment && (
            <div className="p-3 space-y-3">
              {/* Revision / Status Pills */}
              <div className="grid grid-cols-3 gap-1.5 text-center text-[10px]">
                <div className="p-1.5 rounded-lg bg-slate-900 border border-slate-800">
                  <span className="text-slate-400 block">Revision</span>
                  <span className="font-mono font-bold text-cyan-400">v{version}</span>
                </div>
                <div className="p-1.5 rounded-lg bg-slate-900 border border-slate-800">
                  <span className="text-slate-400 block">Congested</span>
                  <span className="font-mono font-bold text-amber-400">{modifiedCount - blockedCount}</span>
                </div>
                <div className="p-1.5 rounded-lg bg-slate-900 border border-slate-800">
                  <span className="text-slate-400 block">Blocked</span>
                  <span className="font-mono font-bold text-red-400">{blockedCount}</span>
                </div>
              </div>

              {/* Presets */}
              <div className="space-y-1.5">
                <label className="text-[10px] font-bold uppercase tracking-wider text-slate-400 flex items-center justify-between">
                  <span>Demonstration Presets</span>
                  {activePreset && (
                    <span className="text-amber-400 text-[9px] font-mono">Active</span>
                  )}
                </label>
                <div className="flex gap-1.5">
                  <select
                    value={selectedPresetId}
                    onChange={(e) => setSelectedPresetId(e.target.value)}
                    className="flex-1 bg-slate-900 border border-slate-700/80 rounded-lg px-2 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-blue-500"
                  >
                    {scenarioPresets.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                  <button
                    onClick={handleApplyPreset}
                    disabled={isLoadingScenario}
                    className="px-2.5 py-1.5 bg-amber-600 hover:bg-amber-500 text-white rounded-lg text-xs font-bold transition-all disabled:opacity-50 shrink-0"
                    title="Apply Demonstration Preset"
                  >
                    Apply
                  </button>
                </div>
              </div>

              {/* Traffic Multipliers */}
              <div className="space-y-1.5">
                <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block">
                  Traffic Multiplier
                </span>
                <div className="grid grid-cols-2 gap-1.5">
                  {trafficLevels.map((t) => {
                    const isSelected = trafficLevelToApply === t.level;
                    return (
                      <button
                        key={t.level}
                        type="button"
                        onClick={() => {
                          setTrafficLevelToApply(t.level);
                          applyTraffic(undefined, t.level, undefined);
                        }}
                        className={`p-1.5 rounded-lg border text-left transition-all flex items-center justify-between ${
                          isSelected
                            ? `${t.bg} ${t.border} ring-1 ring-blue-500`
                            : 'bg-slate-900/60 border-slate-800 hover:border-slate-700 text-slate-400'
                        }`}
                      >
                        <span className={`text-[11px] font-bold ${isSelected ? t.color : 'text-slate-300'}`}>
                          {t.label}
                        </span>
                        <span className="text-[10px] font-mono text-slate-400">{t.mult}</span>
                      </button>
                    );
                  })}
                </div>
                <button
                  onClick={handleApplyTraffic}
                  disabled={isLoadingScenario}
                  className="w-full py-1.5 bg-blue-600/80 hover:bg-blue-600 text-white rounded-lg text-xs font-semibold transition-all disabled:opacity-50 mt-1"
                >
                  Apply Traffic ({selectedEdgeIds.length > 0 ? `${selectedEdgeIds.length} Selected` : 'Network Wide'})
                </button>

                <div className="p-2 bg-slate-900/80 border border-slate-800 rounded-lg text-[10px] text-slate-400 space-y-0.5 mt-1">
                  <p>
                    <span className="text-amber-400 font-bold">Traffic Invariant:</span> Multiplier scales effective speed & travel time. Physical distance ($m$) remains unchanged.
                  </p>
                </div>
              </div>

              {/* Road Closures */}
              <div className="space-y-1.5 pt-2 border-t border-slate-800/60">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                    Road Closures
                  </span>
                  <button
                    onClick={toggleRoadSelectMode}
                    className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold transition-all ${
                      selectionMode === 'ROAD_SELECT'
                        ? 'bg-amber-500 text-slate-950 shadow-md'
                        : 'bg-slate-800 text-slate-300 hover:text-white'
                    }`}
                  >
                    <MousePointerClick className="w-3 h-3" />
                    {selectionMode === 'ROAD_SELECT' ? 'Selecting Active' : 'Select on Map'}
                  </button>
                </div>

                <div className="flex items-center justify-between text-xs px-2 py-1 bg-slate-900 rounded-lg border border-slate-800">
                  <span className="text-slate-400 text-[11px]">Selected:</span>
                  <div className="flex items-center gap-1.5">
                    <span className="font-mono font-bold text-amber-400 text-xs">{selectedEdgeIds.length} roads</span>
                    {selectedEdgeIds.length > 0 && (
                      <button
                        onClick={clearSelectedEdges}
                        className="text-[10px] text-slate-400 hover:text-red-400 underline"
                      >
                        Clear
                      </button>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-1.5 text-[11px] text-slate-300">
                  <input
                    type="checkbox"
                    id="sidebarTwoWayCheckbox"
                    checked={bothDirectionsClosure}
                    onChange={(e) => setBothDirectionsClosure(e.target.checked)}
                    className="rounded border-slate-700 bg-slate-900 text-red-600"
                  />
                  <label htmlFor="sidebarTwoWayCheckbox" className="cursor-pointer text-slate-400">
                    Both Directions (Forward & Reverse)
                  </label>
                </div>

                <div className="grid grid-cols-2 gap-1.5">
                  <button
                    onClick={handleBlockEdges}
                    disabled={isLoadingScenario || selectedEdgeIds.length === 0}
                    className="py-1.5 bg-red-600 hover:bg-red-500 disabled:opacity-40 text-white rounded-lg text-xs font-bold transition-all flex items-center justify-center gap-1"
                  >
                    <Lock className="w-3 h-3" />
                    Block
                  </button>
                  <button
                    onClick={handleUnblockEdges}
                    disabled={isLoadingScenario || selectedEdgeIds.length === 0}
                    className="py-1.5 bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-slate-200 rounded-lg text-xs font-bold transition-all flex items-center justify-center gap-1"
                  >
                    <Unlock className="w-3 h-3" />
                    Unblock
                  </button>
                </div>

                {/* Heavy Rain & Waterlogging Zone Tool */}
                <div className="pt-2 border-t border-slate-800/60 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-cyan-400 flex items-center gap-1">
                      <CloudRain className="w-3 h-3" />
                      Rain & Waterlogging
                    </span>
                  </div>
                  <button
                    onClick={() => setSelectionMode(selectionMode === 'WATERLOG' ? 'NONE' : 'WATERLOG')}
                    disabled={isLoadingScenario}
                    className={`w-full py-1.5 px-2.5 rounded-lg text-xs font-bold transition-all flex items-center justify-center gap-1.5 border ${
                      selectionMode === 'WATERLOG'
                        ? 'bg-cyan-500 text-slate-950 border-cyan-300 shadow-md shadow-cyan-500/30'
                        : 'bg-cyan-950/40 hover:bg-cyan-900/50 text-cyan-300 border-cyan-500/30'
                    }`}
                  >
                    <CloudRain className="w-3.5 h-3.5" />
                    {selectionMode === 'WATERLOG' ? 'Click Map to Drop Flood...' : 'Drop Waterlogging Zone'}
                  </button>
                  <p className="text-[10px] text-slate-400 leading-snug">
                    Blocks flooded core (120m) & slows surrounding runoff roads (300m, 2.5x).
                  </p>
                </div>

                <button
                  onClick={() => resetScenario()}
                  disabled={isLoadingScenario || (modifiedCount === 0 && blockedCount === 0)}
                  className="w-full py-1 rounded-lg text-slate-400 hover:text-slate-200 text-[11px] font-semibold border border-slate-800 hover:bg-slate-800/60 transition-all flex items-center justify-center gap-1 mt-1"
                >
                  <RotateCcw className="w-3 h-3" />
                  Reset Closures & Traffic
                </button>
              </div>
            </div>
          )}
        </section>

        {/* SECTION D: TELEMETRY & LIVE METRICS */}
        <section className="bg-slate-950/70 border border-slate-800/80 rounded-xl overflow-hidden shadow-sm">
          <button
            type="button"
            onClick={() => toggleSection('telemetry')}
            className="w-full px-3 py-2.5 bg-slate-900/60 hover:bg-slate-900/90 flex items-center justify-between text-left transition-colors border-b border-slate-800/50"
          >
            <span className="text-xs font-bold text-slate-200 flex items-center gap-2">
              <Activity className="w-3.5 h-3.5 text-cyan-400" />
              Live Telemetry & Metrics
            </span>
            <div className="flex items-center gap-2">
              {result && (
                <span className={`text-[10px] font-mono px-2 py-0.5 rounded-full ${
                  result.solution_found ? 'bg-emerald-500/10 text-emerald-400' : 'bg-red-500/10 text-red-400'
                }`}>
                  {result.solution_found ? 'Route Found' : 'No Route'}
                </span>
              )}
              {openSections.telemetry ? (
                <ChevronUp className="w-3.5 h-3.5 text-slate-400" />
              ) : (
                <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
              )}
            </div>
          </button>

          {openSections.telemetry && (
            <div className="p-3 space-y-3">
              {/* Event Badge */}
              <div className="p-2 rounded-lg bg-slate-900 border border-slate-800/80 flex items-center justify-between">
                <span className="text-[10px] text-slate-400 uppercase font-bold">Search Event:</span>
                {currentEvent ? (
                  <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-blue-500/10 text-blue-300 border border-blue-500/20 animate-pulse">
                    {currentEvent.event_type} {currentEvent.node_id ? `#${currentEvent.node_id}` : ''}
                  </span>
                ) : (
                  <span className="text-[10px] font-mono text-slate-500">IDLE / READY</span>
                )}
              </div>

              {/* Metrics Grid */}
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="p-2 rounded-lg bg-slate-900/60 border border-slate-800 space-y-0.5">
                  <span className="text-[10px] text-slate-400 block">Total Cost</span>
                  <span className="font-mono font-bold text-white text-xs">
                    {result ? result.total_objective_cost.toFixed(1) : '—'}
                  </span>
                </div>

                <div className="p-2 rounded-lg bg-slate-900/60 border border-slate-800 space-y-0.5">
                  <span className="text-[10px] text-slate-400 block">Distance</span>
                  <span className="font-mono font-bold text-emerald-400 text-xs">
                    {result ? `${(result.metrics?.path_length_meters ?? result.total_distance_meters).toFixed(0)} m` : '—'}
                  </span>
                </div>

                <div className="p-2 rounded-lg bg-slate-900/60 border border-slate-800 space-y-0.5">
                  <span className="text-[10px] text-slate-400 block">Travel Time</span>
                  <span className="font-mono font-bold text-amber-400 text-xs">
                    {result ? `${(result.metrics?.path_travel_time_seconds ?? result.total_travel_time_seconds).toFixed(1)} s` : '—'}
                  </span>
                </div>

                <div className="p-2 rounded-lg bg-slate-900/60 border border-slate-800 space-y-0.5">
                  <span className="text-[10px] text-slate-400 block">Execution Time</span>
                  <span className="font-mono font-bold text-cyan-400 text-xs">
                    {result && result.metrics ? `${result.metrics.execution_time_ms.toFixed(2)} ms` : '—'}
                  </span>
                </div>

                <div className="p-2 rounded-lg bg-slate-900/60 border border-slate-800 space-y-0.5">
                  <span className="text-[10px] text-slate-400 block">Nodes Expanded</span>
                  <span className="font-mono font-bold text-purple-400 text-xs">
                    {expandedNodeIds.size || (result?.metrics?.nodes_expanded ?? 0)}
                  </span>
                </div>

                <div className="p-2 rounded-lg bg-slate-900/60 border border-slate-800 space-y-0.5">
                  <span className="text-[10px] text-slate-400 block">Frontier Discovered</span>
                  <span className="font-mono font-bold text-sky-400 text-xs">
                    {discoveredNodeIds.size || (result?.metrics?.nodes_discovered ?? 0)}
                  </span>
                </div>
              </div>

              {/* Traversed Route Path & Street Directions */}
              {result?.solution_found && routeDetails.rawSegments.length > 0 && (
                <div className="p-2.5 rounded-lg bg-slate-900/90 border border-emerald-500/30 space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[11px] font-bold text-emerald-300 flex items-center gap-1.5">
                      <Navigation className="w-3 h-3 text-emerald-400" />
                      Route Path ({routeDetails.rawSegments.length} hops)
                    </span>
                    <button
                      type="button"
                      onClick={() => setShowRawEdgeIds((v) => !v)}
                      className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-[10px] font-mono text-slate-300 border border-slate-700 transition-colors"
                    >
                      {showRawEdgeIds ? 'Street View' : 'Node/Edge IDs'}
                    </button>
                  </div>

                  <div className="max-h-48 overflow-y-auto space-y-1 pr-1 custom-scrollbar">
                    {!showRawEdgeIds ? (
                      routeDetails.groupedStreets.map((st) => (
                        <div
                          key={`st-${st.step}-${st.name}`}
                          className="flex items-center justify-between gap-2 px-2 py-1.5 rounded bg-slate-950/70 border border-slate-800/80 text-[11px]"
                        >
                          <div className="flex items-center gap-1.5 min-w-0">
                            <span className="text-[10px] font-mono font-bold text-emerald-400 shrink-0">
                              {st.step}.
                            </span>
                            <span className="text-slate-200 font-medium truncate" title={st.name}>
                              {st.name}
                            </span>
                          </div>
                          <span className="text-[10px] font-mono text-slate-400 shrink-0">
                            {st.segmentCount} seg · {Math.round(st.lengthMeters)}m
                          </span>
                        </div>
                      ))
                    ) : (
                      routeDetails.rawSegments.map((seg) => (
                        <div
                          key={`seg-${seg.step}-${seg.edgeId}`}
                          className="px-2 py-1.5 rounded bg-slate-950/70 border border-slate-800/80 text-[10px] space-y-0.5"
                        >
                          <div className="flex items-center justify-between text-slate-200 font-semibold">
                            <span className="truncate">
                              #{seg.step} {seg.name}
                            </span>
                            <span className="font-mono text-emerald-400 shrink-0">
                              {Math.round(seg.length)}m
                            </span>
                          </div>
                          <div className="font-mono text-[9px] text-slate-400 flex items-center justify-between gap-1">
                            <span className="truncate">
                              {seg.u} → {seg.v}
                            </span>
                            <span className="text-cyan-400/80 shrink-0">
                              {seg.edgeId}
                            </span>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}

              {/* Theory Summary Card */}
              <div className="p-2.5 rounded-lg bg-slate-900/90 border border-slate-800 text-[11px] space-y-1.5">
                <div className="flex items-center justify-between text-slate-300 font-bold">
                  <span className="flex items-center gap-1">
                    <Info className="w-3 h-3 text-blue-400" />
                    Theoretical Guarantees
                  </span>
                  <span className="text-[9px] font-mono text-blue-400">{currentTheory.structure}</span>
                </div>
                <p className="text-[10px] text-slate-400 leading-relaxed">{currentTheory.optimality}</p>
                <div className="text-[10px] font-mono text-cyan-400/90 bg-slate-950 p-1 rounded border border-slate-800/80">
                  {currentTheory.formula}
                </div>
              </div>
            </div>
          )}
        </section>
      </div>
    </aside>
  );
};
