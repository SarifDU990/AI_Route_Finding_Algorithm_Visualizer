import { create } from 'zustand';
import {
  SelectionPoint,
  SelectionMode,
  AlgorithmType,
  OptimizationObjective,
  AlgorithmRunResponse,
  SearchEvent,
  ViewLayoutMode,
  GraphMetadata,
  GeoJSONFeatureCollection,
  NodeData,
  ScenarioState,
  ScenarioRevision,
  PresetScenario,
  TrafficLevel,
  AlgorithmComparisonResponse,
  AlgorithmTournamentResponse,
  HeuristicLabResponse,
  RouteDiffResponse,
  ExperimentRecord,
  ExperimentCompareResponse,
  RouteComparisonOverlay,
  ComparisonViewFilter
} from '../types';
import {
  runAlgorithm,
  fetchGraphMetadata,
  fetchGraphGeoJSON,
  fetchGraphNodes,
  snapCoordinate,
  fetchScenarioCurrent,
  fetchScenarioHistory,
  fetchScenarioPresets,
  applyScenarioTraffic,
  applyScenarioClosure,
  resetScenario,
  restoreScenarioVersion,
  applyScenarioPreset,
  applyScenarioWaterlogging,
  fetchAlgorithmComparison,
  fetchAlgorithmTournament,
  fetchHeuristicLab,
  fetchRouteDiff,
  fetchSavedExperiments,
  saveNewExperiment,
  deleteExperiment,
  clearAllExperiments,
  compareExperiments
} from '../services/api';

interface VisualizerState {
  // Underlying Road Graph
  graphMetadata: GraphMetadata | null;
  geojsonData: GeoJSONFeatureCollection | null;
  allNodes: NodeData[];
  isLoadingGraph: boolean;
  graphError: string | null;

  // Waypoint & Configuration
  source: SelectionPoint | null;
  destination: SelectionPoint | null;
  selectionMode: SelectionMode;
  selectedAlgorithm: AlgorithmType;
  selectedObjective: OptimizationObjective;
  weightedAStarWeight: number;
  idsMaxDepth: number;
  layoutMode: ViewLayoutMode;

  // Execution & Results
  isExecuting: boolean;
  executionError: string | null;
  result: AlgorithmRunResponse | null;

  // Playback Control
  isPlaying: boolean;
  currentStepIndex: number;
  playbackSpeed: number; // multiplier: 1, 2, 5, 10, 25, 50

  // Derived Visualization State (Consumed simultaneously by Map & Cytoscape)
  activeNodeId: number | null;
  discoveredNodeIds: Set<number>;
  expandedNodeIds: Set<number>;
  exploredEdgeIds: Set<string>;
  finalPathNodeIds: Set<number>;
  finalPathEdgeIds: Set<string>;
  currentEvent: SearchEvent | null;

  // Environmental Scenario State
  scenarioState: ScenarioState | null;
  scenarioRevisions: ScenarioRevision[];
  scenarioPresets: PresetScenario[];
  selectedEdgeIds: string[];
  trafficLevelToApply: TrafficLevel;
  customMultiplierToApply: number;
  bothDirectionsClosure: boolean;
  isLoadingScenario: boolean;
  scenarioError: string | null;

  // Scenario Actions
  loadScenarioState: () => Promise<void>;
  applyTraffic: (edgeIds?: string[], level?: TrafficLevel, customMult?: number) => Promise<void>;
  applyClosure: (edgeIds: string[], isBlocked: boolean, bothDirections?: boolean) => Promise<void>;
  resetScenario: (edgeIds?: string[]) => Promise<void>;
  restoreScenarioVersion: (version: number) => Promise<void>;
  applyPresetScenario: (presetId: string) => Promise<void>;
  applyWaterlogging: (
    lat: number,
    lon: number,
    coreRadius?: number,
    bufferRadius?: number,
    bufferLevel?: TrafficLevel
  ) => Promise<void>;
  toggleSelectedEdge: (edgeId: string) => void;
  clearSelectedEdges: () => void;
  setTrafficLevelToApply: (level: TrafficLevel) => void;
  setCustomMultiplierToApply: (multiplier: number) => void;
  setBothDirectionsClosure: (val: boolean) => void;

  // Phase 7: Comparison, Tournament, Heuristic Lab & Experiments State
  comparisonData: AlgorithmComparisonResponse | null;
  isLoadingComparison: boolean;
  comparisonError: string | null;

  tournamentData: AlgorithmTournamentResponse | null;
  tournamentCriterion: string;
  isLoadingTournament: boolean;
  tournamentError: string | null;

  heuristicLabData: HeuristicLabResponse | null;
  isLoadingHeuristicLab: boolean;
  heuristicLabError: string | null;

  routeDiffData: RouteDiffResponse | null;
  isLoadingRouteDiff: boolean;
  routeDiffError: string | null;

  savedExperiments: ExperimentRecord[];
  isLoadingExperiments: boolean;
  experimentsError: string | null;
  comparedExperimentsResult: ExperimentCompareResponse | null;
  comparisonOverlay: RouteComparisonOverlay | null;

  // Phase 7 Actions
  runComparison: (algorithms?: string[]) => Promise<void>;
  setTournamentCriterion: (criterion: string) => void;
  runTournament: (criterion?: string) => Promise<void>;
  runHeuristicLab: (weights?: number[]) => Promise<void>;
  runRouteDiff: (baselineEdges?: string[], altEdges?: string[]) => Promise<void>;
  loadSavedExperiments: () => Promise<void>;
  saveCurrentAsExperiment: (name?: string, notes?: string) => Promise<void>;
  deleteSavedExperiment: (id: number) => Promise<void>;
  clearAllSavedExperiments: () => Promise<void>;
  compareTwoExperiments: (idA: number, idB: number) => Promise<void>;
  setComparisonViewFilter: (filter: ComparisonViewFilter) => void;
  setComparisonOverlay: (overlay: RouteComparisonOverlay | null) => void;
  clearComparisonOverlay: () => void;
  setComparisonFromExperiments: (expA: ExperimentRecord, expB: ExperimentRecord) => void;
  setComparisonFromActiveAndBaseline: (baselineExp: ExperimentRecord) => void;

  // Actions
  loadGraphData: () => Promise<void>;
  snapWaypoint: (lat: number, lon: number) => Promise<void>;
  setSource: (source: SelectionPoint | null) => void;
  setDestination: (destination: SelectionPoint | null) => void;
  setSelectionMode: (mode: SelectionMode) => void;
  setSelectedAlgorithm: (algo: AlgorithmType) => void;
  setSelectedObjective: (obj: OptimizationObjective) => void;
  setWeightedAStarWeight: (weight: number) => void;
  setIdsMaxDepth: (depth: number) => void;
  setLayoutMode: (mode: ViewLayoutMode) => void;
  setPlaybackSpeed: (speed: number) => void;

  // Execution & Playback Actions
  runSearch: () => Promise<void>;
  play: () => void;
  pause: () => void;
  stepForward: (count?: number) => void;
  stepBackward: () => void;
  jumpToStep: (step: number) => void;
  resetPlayback: () => void;
  clearAll: () => void;
}

// Helper to compute visual state at an arbitrary step index
const computeVisualStateAtStep = (
  events: SearchEvent[],
  stepIndex: number,
  result: AlgorithmRunResponse | null
) => {
  const discovered = new Set<number>();
  const expanded = new Set<number>();
  const exploredEdges = new Set<string>();

  if (!events || events.length === 0 || stepIndex < 0) {
    return {
      activeNodeId: null,
      discoveredNodeIds: discovered,
      expandedNodeIds: expanded,
      exploredEdgeIds: exploredEdges,
      finalPathNodeIds: new Set<number>(),
      finalPathEdgeIds: new Set<string>(),
      currentEvent: null,
    };
  }

  const boundedIndex = Math.min(stepIndex, events.length - 1);

  for (let i = 0; i <= boundedIndex; i++) {
    const ev = events[i];
    if (ev.node_id !== undefined && ev.node_id !== null) {
      if (ev.event_type === 'START' || ev.event_type === 'NODE_DISCOVERED') {
        discovered.add(ev.node_id);
      } else if (ev.event_type === 'NODE_EXPANDED') {
        expanded.add(ev.node_id);
        discovered.add(ev.node_id);
      }
    }
    if (ev.edge_id) {
      exploredEdges.add(ev.edge_id);
    }
  }

  const currentEvent = events[boundedIndex];
  const activeNodeId = currentEvent ? currentEvent.node_id : null;

  // Reveal final path when playback reaches the end
  const isFinished = boundedIndex >= events.length - 1;
  const finalPathNodeIds = isFinished && result?.solution_found ? new Set(result.node_path) : new Set<number>();
  const finalPathEdgeIds = isFinished && result?.solution_found ? new Set(result.edge_path) : new Set<string>();

  return {
    activeNodeId,
    discoveredNodeIds: discovered,
    expandedNodeIds: expanded,
    exploredEdgeIds: exploredEdges,
    finalPathNodeIds,
    finalPathEdgeIds,
    currentEvent,
  };
};

export const useVisualizerStore = create<VisualizerState>((set, get) => ({
  // Road Graph
  graphMetadata: null,
  geojsonData: null,
  allNodes: [],
  isLoadingGraph: false,
  graphError: null,

  // Waypoints & Config
  source: null,
  destination: null,
  selectionMode: 'NONE',
  selectedAlgorithm: 'ASTAR',
  selectedObjective: 'DISTANCE',
  weightedAStarWeight: 1.5,
  idsMaxDepth: 100,
  layoutMode: 'SPLIT',

  isExecuting: false,
  executionError: null,
  result: null,

  isPlaying: false,
  currentStepIndex: -1,
  playbackSpeed: 5,

  activeNodeId: null,
  discoveredNodeIds: new Set<number>(),
  expandedNodeIds: new Set<number>(),
  exploredEdgeIds: new Set<string>(),
  finalPathNodeIds: new Set<number>(),
  finalPathEdgeIds: new Set<string>(),
  currentEvent: null,

  // Environmental Scenario Initial State
  scenarioState: null,
  scenarioRevisions: [],
  scenarioPresets: [],
  selectedEdgeIds: [],
  trafficLevelToApply: 'HEAVY',
  customMultiplierToApply: 2.5,
  bothDirectionsClosure: false,
  isLoadingScenario: false,
  scenarioError: null,

  // Phase 7 Initial State
  comparisonData: null,
  isLoadingComparison: false,
  comparisonError: null,

  tournamentData: null,
  tournamentCriterion: 'cost',
  isLoadingTournament: false,
  tournamentError: null,

  heuristicLabData: null,
  isLoadingHeuristicLab: false,
  heuristicLabError: null,

  routeDiffData: null,
  isLoadingRouteDiff: false,
  routeDiffError: null,

  savedExperiments: [],
  isLoadingExperiments: false,
  experimentsError: null,
  comparedExperimentsResult: null,
  comparisonOverlay: null,

  loadGraphData: async () => {
    // Only load if not already loaded
    if (get().geojsonData && get().allNodes.length > 0) return;

    set({ isLoadingGraph: true, graphError: null });
    try {
      const [meta, geojson, nodesRes] = await Promise.all([
        fetchGraphMetadata(),
        fetchGraphGeoJSON(),
        fetchGraphNodes(10000, 0)
      ]);
      set({
        graphMetadata: meta,
        geojsonData: geojson,
        allNodes: nodesRes.nodes,
        isLoadingGraph: false,
      });
      // Automatically load current environmental scenario
      get().loadScenarioState();
    } catch (err: any) {
      console.error('Failed to load graph data:', err);
      set({
        isLoadingGraph: false,
        graphError: err.message || 'Failed to load road network',
      });
    }
  },

  loadScenarioState: async () => {
    try {
      set({ isLoadingScenario: true, scenarioError: null });
      const [current, history, presets] = await Promise.all([
        fetchScenarioCurrent(),
        fetchScenarioHistory(),
        fetchScenarioPresets()
      ]);
      set({
        scenarioState: current,
        scenarioRevisions: history,
        scenarioPresets: presets,
        isLoadingScenario: false,
      });
    } catch (err: any) {
      console.error('Failed to load scenario state:', err);
      set({
        isLoadingScenario: false,
        scenarioError: err.response?.data?.detail || err.message || 'Failed to load scenario status'
      });
    }
  },

  applyTraffic: async (edgeIds, level, customMult) => {
    try {
      set({ isLoadingScenario: true, scenarioError: null });
      const targets = edgeIds || get().selectedEdgeIds;
      const lvl = level || get().trafficLevelToApply;
      const mult = customMult !== undefined ? customMult : get().customMultiplierToApply;

      const res = await applyScenarioTraffic({
        edge_ids: targets.length > 0 ? targets : undefined,
        traffic_level: lvl,
        custom_multiplier: mult
      });

      set({
        scenarioState: res.current_state,
        isLoadingScenario: false,
        selectedEdgeIds: []
      });
      const hist = await fetchScenarioHistory();
      set({ scenarioRevisions: hist });

      if (get().source && get().destination && get().result) {
        if (get().selectedObjective === 'DISTANCE') {
          set({ selectedObjective: 'TIME' });
        }
        await get().runSearch();
      }
    } catch (err: any) {
      console.error('Failed to apply traffic:', err);
      set({
        isLoadingScenario: false,
        scenarioError: err.response?.data?.detail || err.message || 'Failed to apply traffic'
      });
    }
  },

  applyClosure: async (edgeIds, isBlocked, bothDirections) => {
    try {
      set({ isLoadingScenario: true, scenarioError: null });
      const targets = edgeIds.length > 0 ? edgeIds : get().selectedEdgeIds;
      if (targets.length === 0) {
        set({ isLoadingScenario: false, scenarioError: 'Please select at least one road segment on map.' });
        return;
      }

      const res = await applyScenarioClosure({
        edge_ids: targets,
        is_blocked: isBlocked,
        both_directions: bothDirections ?? get().bothDirectionsClosure
      });

      set({
        scenarioState: res.current_state,
        isLoadingScenario: false,
        selectedEdgeIds: []
      });
      const hist = await fetchScenarioHistory();
      set({ scenarioRevisions: hist });

      if (get().source && get().destination && get().result) {
        if (get().selectedObjective === 'DISTANCE') {
          set({ selectedObjective: 'TIME' });
        }
        await get().runSearch();
      }
    } catch (err: any) {
      console.error('Failed to apply road closure:', err);
      set({
        isLoadingScenario: false,
        scenarioError: err.response?.data?.detail || err.message || 'Failed to apply road closure'
      });
    }
  },

  resetScenario: async (edgeIds) => {
    try {
      set({ isLoadingScenario: true, scenarioError: null });
      const res = await resetScenario({ edge_ids: edgeIds });
      set({
        scenarioState: res.current_state,
        isLoadingScenario: false,
        selectedEdgeIds: []
      });
      const hist = await fetchScenarioHistory();
      set({ scenarioRevisions: hist });

      if (get().source && get().destination && get().result) {
        if (get().selectedObjective === 'DISTANCE') {
          set({ selectedObjective: 'TIME' });
        }
        await get().runSearch();
      }
    } catch (err: any) {
      console.error('Failed to reset scenario:', err);
      set({
        isLoadingScenario: false,
        scenarioError: err.response?.data?.detail || err.message || 'Failed to reset scenario'
      });
    }
  },

  restoreScenarioVersion: async (version: number) => {
    try {
      set({ isLoadingScenario: true, scenarioError: null });
      const res = await restoreScenarioVersion({ target_version: version });
      set({
        scenarioState: res.current_state,
        isLoadingScenario: false,
        selectedEdgeIds: []
      });
      const hist = await fetchScenarioHistory();
      set({ scenarioRevisions: hist });

      if (get().source && get().destination && get().result) {
        if (get().selectedObjective === 'DISTANCE') {
          set({ selectedObjective: 'TIME' });
        }
        await get().runSearch();
      }
    } catch (err: any) {
      console.error('Failed to restore scenario version:', err);
      set({
        isLoadingScenario: false,
        scenarioError: err.response?.data?.detail || err.message || 'Failed to restore revision'
      });
    }
  },

  applyPresetScenario: async (presetId: string) => {
    try {
      set({ isLoadingScenario: true, scenarioError: null });
      const res = await applyScenarioPreset({ preset_id: presetId });
      set({
        scenarioState: res.current_state,
        isLoadingScenario: false,
        selectedEdgeIds: []
      });
      const hist = await fetchScenarioHistory();
      set({ scenarioRevisions: hist });

      if (get().source && get().destination && get().result) {
        if (get().selectedObjective === 'DISTANCE') {
          set({ selectedObjective: 'TIME' });
        }
        await get().runSearch();
      }
    } catch (err: any) {
      console.error('Failed to apply preset scenario:', err);
      set({
        isLoadingScenario: false,
        scenarioError: err.response?.data?.detail || err.message || 'Failed to apply preset'
      });
    }
  },

  applyWaterlogging: async (lat, lon, coreRadius = 120, bufferRadius = 300, bufferLevel = 'HEAVY') => {
    try {
      set({ isLoadingScenario: true, scenarioError: null });
      const res = await applyScenarioWaterlogging({
        center_lat: lat,
        center_lon: lon,
        core_radius_meters: coreRadius,
        buffer_radius_meters: bufferRadius,
        buffer_traffic_level: bufferLevel
      });

      set({
        scenarioState: res.current_state,
        isLoadingScenario: false,
        selectionMode: 'NONE',
        selectedEdgeIds: []
      });
      const hist = await fetchScenarioHistory();
      set({ scenarioRevisions: hist });

      if (get().source && get().destination && get().result) {
        if (get().selectedObjective === 'DISTANCE') {
          set({ selectedObjective: 'TIME' });
        }
        await get().runSearch();
      }
    } catch (err: any) {
      console.error('Failed to simulate waterlogging:', err);
      set({
        isLoadingScenario: false,
        scenarioError: err.response?.data?.detail || err.message || 'Failed to simulate waterlogging'
      });
    }
  },

  toggleSelectedEdge: (edgeId: string) => {
    const cur = get().selectedEdgeIds;
    if (cur.includes(edgeId)) {
      set({ selectedEdgeIds: cur.filter(id => id !== edgeId) });
    } else {
      set({ selectedEdgeIds: [...cur, edgeId] });
    }
  },

  clearSelectedEdges: () => set({ selectedEdgeIds: [] }),
  setTrafficLevelToApply: (trafficLevelToApply) => set({ trafficLevelToApply }),
  setCustomMultiplierToApply: (customMultiplierToApply) => set({ customMultiplierToApply }),
  setBothDirectionsClosure: (bothDirectionsClosure) => set({ bothDirectionsClosure }),

  snapWaypoint: async (lat: number, lon: number) => {
    const { selectionMode } = get();
    if (selectionMode === 'NONE') return;

    try {
      const snapped = await snapCoordinate(lat, lon, 1000.0);
      const point: SelectionPoint = {
        clickedLat: lat,
        clickedLon: lon,
        snappedNodeId: snapped.snapped_node_id,
        nodeLat: snapped.node_lat,
        nodeLon: snapped.node_lon,
        distanceMeters: snapped.snapping_distance_meters,
      };

      if (selectionMode === 'SOURCE') {
        set({ source: point, selectionMode: 'DESTINATION' });
      } else if (selectionMode === 'DESTINATION') {
        set({ destination: point, selectionMode: 'NONE' });
      }
    } catch (err: any) {
      console.error('Snapping failed:', err);
      const detail = err.response?.data?.detail || err.message || 'Unable to snap to nearest intersection.';
      set({ executionError: detail });
    }
  },

  setSource: (source) => set({ source }),
  setDestination: (destination) => set({ destination }),
  setSelectionMode: (selectionMode) => set({ selectionMode }),
  setSelectedAlgorithm: (selectedAlgorithm) => set({ selectedAlgorithm }),
  setSelectedObjective: (selectedObjective) => set({ selectedObjective }),
  setWeightedAStarWeight: (weightedAStarWeight) => set({ weightedAStarWeight }),
  setIdsMaxDepth: (idsMaxDepth) => set({ idsMaxDepth }),
  setLayoutMode: (layoutMode) => set({ layoutMode }),
  setPlaybackSpeed: (playbackSpeed) => set({ playbackSpeed }),

  runSearch: async () => {
    const { source, destination, selectedAlgorithm, selectedObjective, weightedAStarWeight, idsMaxDepth } = get();

    if (!source || !destination) {
      set({ executionError: 'Please select both Source and Destination waypoints on the map.' });
      return;
    }

    set({ isExecuting: true, executionError: null, isPlaying: false });

    try {
      const response = await runAlgorithm({
        source_node_id: source.snappedNodeId,
        destination_node_id: destination.snappedNodeId,
        algorithm: selectedAlgorithm,
        cost_objective: selectedObjective,
        weight: selectedAlgorithm === 'WEIGHTED_ASTAR' ? weightedAStarWeight : 1.0,
        max_depth: idsMaxDepth,
        max_events: 10000,
      });

      // Jump to step 0 initially so user can start playback
      const initialStep = 0;
      const visualState = computeVisualStateAtStep(response.events, initialStep, response);

      set({
        result: response,
        isExecuting: false,
        currentStepIndex: initialStep,
        ...visualState,
      });
    } catch (err: any) {
      console.error('Failed to execute search algorithm:', err);
      const detail = err.response?.data?.detail || err.message || 'Error executing search algorithm.';
      set({
        executionError: detail,
        isExecuting: false,
        result: null,
        currentStepIndex: -1,
        ...computeVisualStateAtStep([], -1, null),
      });
    }
  },

  play: () => {
    const { result, currentStepIndex } = get();
    if (result && result.events.length > 0 && currentStepIndex >= result.events.length - 1) {
      const visualState = computeVisualStateAtStep(result.events, 0, result);
      set({ currentStepIndex: 0, ...visualState, isPlaying: true });
    } else {
      set({ isPlaying: true });
    }
  },
  pause: () => set({ isPlaying: false }),

  stepForward: (count: number = 1) => {
    const { result, currentStepIndex } = get();
    if (!result || !result.events.length) return;

    if (currentStepIndex < result.events.length - 1) {
      const nextStep = Math.min(result.events.length - 1, currentStepIndex + count);
      const visualState = computeVisualStateAtStep(result.events, nextStep, result);
      set({
        currentStepIndex: nextStep,
        ...visualState,
        isPlaying: nextStep < result.events.length - 1,
      });
    } else {
      set({ isPlaying: false });
    }
  },

  stepBackward: () => {
    const { result, currentStepIndex } = get();
    if (!result || !result.events.length) return;

    if (currentStepIndex > 0) {
      const prevStep = currentStepIndex - 1;
      const visualState = computeVisualStateAtStep(result.events, prevStep, result);
      set({
        currentStepIndex: prevStep,
        isPlaying: false,
        ...visualState,
      });
    }
  },

  jumpToStep: (step: number) => {
    const { result } = get();
    if (!result || !result.events.length) return;

    const bounded = Math.max(0, Math.min(step, result.events.length - 1));
    const visualState = computeVisualStateAtStep(result.events, bounded, result);
    set({
      currentStepIndex: bounded,
      ...visualState,
    });
  },

  resetPlayback: () => {
    const { result } = get();
    if (!result || !result.events.length) return;

    const visualState = computeVisualStateAtStep(result.events, 0, result);
    set({
      currentStepIndex: 0,
      isPlaying: false,
      ...visualState,
    });
  },

  clearAll: () => {
    set({
      source: null,
      destination: null,
      result: null,
      currentStepIndex: -1,
      isPlaying: false,
      executionError: null,
      ...computeVisualStateAtStep([], -1, null),
    });
  },

  // ============================================================================
  // Phase 7 Actions Implementation
  // ============================================================================

  runComparison: async (algorithms) => {
    const { source, destination, selectedObjective, weightedAStarWeight } = get();
    if (!source || !destination) {
      set({ comparisonError: 'Please select both Source and Destination nodes.' });
      return;
    }
    set({ isLoadingComparison: true, comparisonError: null });
    try {
      const data = await fetchAlgorithmComparison({
        source_node_id: source.snappedNodeId,
        destination_node_id: destination.snappedNodeId,
        cost_objective: selectedObjective,
        algorithms: algorithms || ['BFS', 'DFS', 'UCS', 'IDS', 'ASTAR', 'WEIGHTED_ASTAR'],
        weight: weightedAStarWeight
      });
      set({ comparisonData: data, isLoadingComparison: false });
    } catch (err: any) {
      console.error('Failed to run algorithm comparison:', err);
      set({
        isLoadingComparison: false,
        comparisonError: err.response?.data?.detail || err.message || 'Failed to execute algorithm comparison.'
      });
    }
  },

  setTournamentCriterion: (criterion) => {
    set({ tournamentCriterion: criterion });
  },

  runTournament: async (criterion) => {
    const { source, destination, selectedObjective, tournamentCriterion } = get();
    if (!source || !destination) {
      set({ tournamentError: 'Please select both Source and Destination nodes.' });
      return;
    }
    const crit = criterion || tournamentCriterion || 'cost';
    set({ isLoadingTournament: true, tournamentError: null });
    try {
      const data = await fetchAlgorithmTournament({
        source_node_id: source.snappedNodeId,
        destination_node_id: destination.snappedNodeId,
        cost_objective: selectedObjective,
        criterion: crit
      });
      set({ tournamentData: data, tournamentCriterion: crit, isLoadingTournament: false });
    } catch (err: any) {
      console.error('Failed to run tournament:', err);
      set({
        isLoadingTournament: false,
        tournamentError: err.response?.data?.detail || err.message || 'Failed to execute tournament.'
      });
    }
  },

  runHeuristicLab: async (weights) => {
    const { source, destination, selectedObjective } = get();
    if (!source || !destination) {
      set({ heuristicLabError: 'Please select both Source and Destination nodes.' });
      return;
    }
    set({ isLoadingHeuristicLab: true, heuristicLabError: null });
    try {
      const data = await fetchHeuristicLab({
        source_node_id: source.snappedNodeId,
        destination_node_id: destination.snappedNodeId,
        cost_objective: selectedObjective,
        weights: weights || [1.0, 1.25, 1.5, 2.0, 3.0, 5.0]
      });
      set({ heuristicLabData: data, isLoadingHeuristicLab: false });
    } catch (err: any) {
      console.error('Failed to run heuristic lab:', err);
      set({
        isLoadingHeuristicLab: false,
        heuristicLabError: err.response?.data?.detail || err.message || 'Failed to execute heuristic lab.'
      });
    }
  },

  runRouteDiff: async (baselineEdges, altEdges) => {
    const { result } = get();
    const base = baselineEdges || result?.edge_path || [];
    const alt = altEdges || [];

    if (!base.length || !alt.length) {
      set({ routeDiffError: 'Both baseline path and alternative path are required for route diff.' });
      return;
    }
    set({ isLoadingRouteDiff: true, routeDiffError: null });
    try {
      const data = await fetchRouteDiff({
        baseline_edge_path: base,
        alternative_edge_path: alt
      });
      set({ routeDiffData: data, isLoadingRouteDiff: false });
    } catch (err: any) {
      console.error('Failed to run route diff:', err);
      set({
        isLoadingRouteDiff: false,
        routeDiffError: err.response?.data?.detail || err.message || 'Failed to compute route diff.'
      });
    }
  },

  loadSavedExperiments: async () => {
    set({ isLoadingExperiments: true, experimentsError: null });
    try {
      const list = await fetchSavedExperiments();
      set({ savedExperiments: list, isLoadingExperiments: false });
    } catch (err: any) {
      console.error('Failed to load saved experiments:', err);
      set({
        isLoadingExperiments: false,
        experimentsError: err.response?.data?.detail || err.message || 'Failed to load saved experiments.'
      });
    }
  },

  saveCurrentAsExperiment: async (name, notes) => {
    const { result, source, destination, selectedAlgorithm, selectedObjective, weightedAStarWeight, scenarioState } = get();
    if (!result || !source || !destination) {
      set({ experimentsError: 'No active completed search result to save.' });
      return;
    }
    set({ isLoadingExperiments: true, experimentsError: null });
    try {
      await saveNewExperiment({
        name: name || `${selectedAlgorithm} Route Run`,
        algorithm: selectedAlgorithm,
        source_node: source.snappedNodeId,
        destination_node: destination.snappedNodeId,
        cost_objective: selectedObjective,
        weight: selectedAlgorithm === 'WEIGHTED_ASTAR' ? weightedAStarWeight : 1.0,
        scenario_version: scenarioState?.version || 0,
        scenario_preset: scenarioState?.active_preset || null,
        nodes_expanded: result.metrics.nodes_expanded,
        nodes_generated: result.metrics.nodes_generated,
        max_frontier_size: result.metrics.max_frontier_size,
        execution_time_ms: result.metrics.execution_time_ms,
        path_distance_m: result.total_distance_meters,
        path_cost: result.total_objective_cost,
        travel_time_s: result.total_travel_time_seconds,
        solution_found: result.solution_found,
        hops_count: result.node_path.length > 1 ? result.node_path.length - 1 : 0,
        node_path: result.node_path,
        edge_path: result.edge_path,
        notes: notes || null
      });
      const list = await fetchSavedExperiments();
      set({ savedExperiments: list, isLoadingExperiments: false });
    } catch (err: any) {
      console.error('Failed to save experiment:', err);
      set({
        isLoadingExperiments: false,
        experimentsError: err.response?.data?.detail || err.message || 'Failed to save experiment.'
      });
    }
  },

  deleteSavedExperiment: async (id) => {
    try {
      await deleteExperiment(id);
      const list = await fetchSavedExperiments();
      set({ savedExperiments: list });
    } catch (err: any) {
      console.error('Failed to delete experiment:', err);
    }
  },

  clearAllSavedExperiments: async () => {
    try {
      await clearAllExperiments();
      set({ savedExperiments: [], comparedExperimentsResult: null });
    } catch (err: any) {
      console.error('Failed to clear experiments:', err);
    }
  },

  compareTwoExperiments: async (idA, idB) => {
    set({ isLoadingExperiments: true, experimentsError: null });
    try {
      const comp = await compareExperiments(idA, idB);
      set({ comparedExperimentsResult: comp, isLoadingExperiments: false });
      if (comp.experiment_a && comp.experiment_b) {
        get().setComparisonFromExperiments(comp.experiment_a, comp.experiment_b);
      }
    } catch (err: any) {
      console.error('Failed to compare experiments:', err);
      set({
        isLoadingExperiments: false,
        experimentsError: err.response?.data?.detail || err.message || 'Failed to compare experiments.'
      });
    }
  },

  setComparisonViewFilter: (viewFilter) => {
    const { comparisonOverlay } = get();
    if (comparisonOverlay) {
      set({ comparisonOverlay: { ...comparisonOverlay, viewFilter } });
    }
  },

  setComparisonOverlay: (comparisonOverlay) => set({ comparisonOverlay }),

  clearComparisonOverlay: () => set({ comparisonOverlay: null, comparedExperimentsResult: null }),

  setComparisonFromExperiments: (expA, expB) => {
    const baseEdges = expA.edge_path || [];
    const altEdges = expB.edge_path || [];

    const baseSet = new Set(baseEdges);
    const altSet = new Set(altEdges);

    const common = baseEdges.filter((e) => altSet.has(e));
    const removed = baseEdges.filter((e) => !altSet.has(e));
    const added = altEdges.filter((e) => !baseSet.has(e));

    const overlay: RouteComparisonOverlay = {
      baselineExperimentId: expA.id,
      baselineName: expA.name || `${expA.algorithm} Baseline`,
      baselineAlgorithm: expA.algorithm,
      baselineScenarioVersion: expA.scenario_version,
      baselineNodePath: expA.node_path || [],
      baselineEdgePath: baseEdges,
      baselineDistanceM: expA.path_distance_m,
      baselineTravelTimeS: expA.travel_time_s,
      baselineCost: expA.path_cost,

      updatedExperimentId: expB.id,
      updatedName: expB.name || `${expB.algorithm} Replanned`,
      updatedAlgorithm: expB.algorithm,
      updatedScenarioVersion: expB.scenario_version,
      updatedNodePath: expB.node_path || [],
      updatedEdgePath: altEdges,
      updatedDistanceM: expB.path_distance_m,
      updatedTravelTimeS: expB.travel_time_s,
      updatedCost: expB.path_cost,

      commonEdgeIds: common,
      removedEdgeIds: removed,
      addedDetourEdgeIds: added,

      viewFilter: 'BOTH'
    };

    set({ comparisonOverlay: overlay });
  },

  setComparisonFromActiveAndBaseline: (baselineExp) => {
    const { result, scenarioState, selectedAlgorithm } = get();
    if (!result) return;

    const baseEdges = baselineExp.edge_path || [];
    const altEdges = result.edge_path || [];

    const baseSet = new Set(baseEdges);
    const altSet = new Set(altEdges);

    const common = baseEdges.filter((e) => altSet.has(e));
    const removed = baseEdges.filter((e) => !altSet.has(e));
    const added = altEdges.filter((e) => !baseSet.has(e));

    const overlay: RouteComparisonOverlay = {
      baselineExperimentId: baselineExp.id,
      baselineName: baselineExp.name || `${baselineExp.algorithm} Baseline`,
      baselineAlgorithm: baselineExp.algorithm,
      baselineScenarioVersion: baselineExp.scenario_version,
      baselineNodePath: baselineExp.node_path || [],
      baselineEdgePath: baseEdges,
      baselineDistanceM: baselineExp.path_distance_m,
      baselineTravelTimeS: baselineExp.travel_time_s,
      baselineCost: baselineExp.path_cost,

      updatedExperimentId: null,
      updatedName: `Current Replanned (${selectedAlgorithm})`,
      updatedAlgorithm: selectedAlgorithm,
      updatedScenarioVersion: scenarioState?.version || 0,
      updatedNodePath: result.node_path || [],
      updatedEdgePath: altEdges,
      updatedDistanceM: result.total_distance_meters,
      updatedTravelTimeS: result.total_travel_time_seconds,
      updatedCost: result.total_objective_cost,

      commonEdgeIds: common,
      removedEdgeIds: removed,
      addedDetourEdgeIds: added,

      viewFilter: 'BOTH'
    };

    set({ comparisonOverlay: overlay });
  },
}));

if (typeof window !== 'undefined') {
  (window as any).__visualizerStore = useVisualizerStore;
}

