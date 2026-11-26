export interface HealthStatus {
  status: string;
  app_name: string;
  version: string;
  timestamp: string;
  active_area: string;
  environment: {
    python_version: string;
    os: string;
    os_release: string;
    architecture: string;
  };
}

export interface BoundingBox {
  south: number;
  west: number;
  north: number;
  east: number;
}

export interface GraphStatistics {
  total_nodes: number;
  total_directed_edges: number;
  parallel_edges_count: number;
  oneway_edges_count: number;
  twoway_edges_count: number;
  total_road_length_meters: number;
  total_road_length_km: number;
  weakly_connected_components: number;
  strongly_connected_components: number;
  largest_scc_nodes: number;
  largest_scc_edges: number;
  avg_node_degree: number;
  bounding_box: BoundingBox;
  crs: string;
}

export interface GraphMetadata {
  study_area: string;
  city: string;
  country: string;
  extraction_date: string;
  source: string;
  center: {
    lat: number;
    lon: number;
  };
  statistics: GraphStatistics;
}

export interface NodeData {
  id: number;
  lat: number;
  lon: number;
  street_count: number;
  degree: number;
}

export interface EdgeProperties {
  id: string;
  u: number;
  v: number;
  name: string;
  road_type: string;
  length: number;
  base_speed_kph: number;
  base_travel_time: number;
  oneway: boolean;
}

export interface EdgeData extends EdgeProperties {
  key: number;
  lanes?: string;
  maxspeed?: string;
  is_blocked: boolean;
  traffic_level: string;
  traffic_multiplier: number;
}

export interface GeoJSONGeometry {
  type: string;
  coordinates: [number, number][]; // [lon, lat]
}

export interface GeoJSONFeature {
  type: 'Feature';
  id?: string;
  geometry: GeoJSONGeometry;
  properties: EdgeProperties;
}

export interface GeoJSONFeatureCollection {
  type: 'FeatureCollection';
  features: GeoJSONFeature[];
}

// ----------------- Snapping & Waypoint Selection -----------------

export interface SnapResponse {
  snapped_node_id: number;
  node_lat: number;
  node_lon: number;
  snapping_distance_meters: number;
  haversine_distance_meters: number;
  original_lat: number;
  original_lon: number;
}

export interface SelectionPoint {
  clickedLat: number;
  clickedLon: number;
  snappedNodeId: number;
  nodeLat: number;
  nodeLon: number;
  distanceMeters: number;
}

export type SelectionMode = 'NONE' | 'SOURCE' | 'DESTINATION' | 'ROAD_SELECT' | 'WATERLOG';

export type AlgorithmType = 'BFS' | 'DFS' | 'UCS' | 'IDS' | 'ASTAR' | 'WEIGHTED_ASTAR';

export type OptimizationObjective = 'DISTANCE' | 'TIME' | 'GENERALIZED';

export type TrafficLevel = 'FREE_FLOW' | 'MODERATE' | 'HEAVY' | 'SEVERE';

export interface LatLng {
  lat: number;
  lon: number;
}

export type SearchEventType =
  | 'START'
  | 'NODE_DISCOVERED'
  | 'NODE_EXPANDED'
  | 'EDGE_RELAXED'
  | 'NODE_REVISITED'
  | 'GOAL_FOUND'
  | 'SEARCH_FAILED'
  | 'DEPTH_ITERATION_START';

export interface SearchEvent {
  step: number;
  event_type: SearchEventType;
  node_id: number;
  neighbor_id?: number | null;
  edge_id?: string | null;
  g_cost?: number | null;
  f_cost?: number | null;
  depth?: number | null;
  frontier_size: number;
}

export interface SearchMetrics {
  nodes_discovered: number;
  unique_nodes_visited: number;
  nodes_expanded: number;
  edges_examined: number;
  nodes_generated: number;
  revisit_count: number;
  max_frontier_size: number;
  execution_time_ms: number;
  path_length_meters: number;
  path_travel_time_seconds: number;
  objective_cost: number;
  solution_found: boolean;
  completeness_status: string;
  optimality_guarantee: string;
  optimality_bound_factor?: number | null;
}

export interface AlgorithmRunRequest {
  source_node_id: number;
  destination_node_id: number;
  algorithm: AlgorithmType;
  cost_objective: OptimizationObjective;
  weight?: number;
  max_depth?: number;
  max_events?: number;
}

export interface AlgorithmRunResponse {
  algorithm: string;
  source: number;
  destination: number;
  cost_objective: OptimizationObjective;
  solution_found: boolean;
  node_path: number[];
  edge_path: string[];
  total_distance_meters: number;
  total_travel_time_seconds: number;
  total_objective_cost: number;
  metrics: SearchMetrics;
  events: SearchEvent[];
  execution_status: string;
}

export interface AlgorithmInfo {
  id: string;
  name: string;
  category: string;
  frontier_type: string;
  time_complexity: string;
  space_complexity: string;
  completeness: string;
  optimality: string;
  description: string;
}

// ----------------- Playback & Visualizer State -----------------

export interface VisualStepState {
  currentStep: number;
  currentEvent: SearchEvent | null;
  activeNodeId: number | null;
  discoveredNodeIds: Set<number>;
  expandedNodeIds: Set<number>;
  exploredEdgeIds: Set<string>;
  finalPathNodeIds: Set<number>;
  finalPathEdgeIds: Set<string>;
  isCompleted: boolean;
}

export type ViewLayoutMode = 'SPLIT' | 'MAP_ONLY' | 'GRAPH_ONLY';

// ----------------- Phase 6: Environmental Constraints & Scenarios -----------------

export interface ModifiedEdgeDetail {
  edge_id: string;
  u: number;
  v: number;
  name: string;
  road_type: string;
  traffic_level: TrafficLevel | string;
  traffic_multiplier: number;
  is_blocked: boolean;
  base_speed_kph: number;
  effective_speed_kph: number;
  length: number;
}

export interface ScenarioState {
  scenario_id: string;
  version: number;
  active_preset: string | null;
  modified_edges_count: number;
  blocked_edges_count: number;
  modified_edges: Record<string, ModifiedEdgeDetail>;
  multipliers_config: Record<string, number>;
}

export interface ScenarioRevision {
  version: number;
  scenario_id: string;
  timestamp: string;
  description: string;
  changed_edges_count: number;
  blocked_edges_count: number;
}

export interface PresetScenario {
  id: string;
  name: string;
  description: string;
  traffic_level?: TrafficLevel | null;
  closure_count: number;
  affected_roads: string[];
}

export interface TrafficUpdateRequest {
  edge_ids?: string[];
  traffic_level?: TrafficLevel;
  custom_multiplier?: number;
  area_bbox?: {
    min_lat: number;
    min_lon: number;
    max_lat: number;
    max_lon: number;
  };
  road_names?: string[];
}

export interface RoadClosureRequest {
  edge_ids: string[];
  is_blocked: boolean;
  both_directions?: boolean;
}

export interface ResetRequest {
  edge_ids?: string[];
}

export interface RestoreRequest {
  target_version: number;
}

export interface ApplyPresetRequest {
  preset_id: string;
}

export interface WaterloggingRequest {
  center_lat: number;
  center_lon: number;
  core_radius_meters?: number;
  buffer_radius_meters?: number;
  buffer_traffic_level?: TrafficLevel;
}

// ============================================================================
// Phase 7: Comparison, Tournament, Heuristic Lab & Experiment Models
// ============================================================================

export interface AlgorithmComparisonSummaryItem {
  algorithm: string;
  name: string;
  category: string;
  solution_found: boolean;
  nodes_expanded: number;
  nodes_generated: number;
  unique_nodes_visited: number;
  max_frontier_size: number;
  execution_time_ms: number;
  path_distance_m: number;
  path_travel_time_s: number;
  path_cost: number;
  hops_count: number;
  optimality: string;
  node_path: number[];
  edge_path: string[];
}

export interface AlgorithmComparisonResponse {
  source: number;
  destination: number;
  cost_objective: string;
  results: AlgorithmComparisonSummaryItem[];
  best_cost_algorithm: string;
  fastest_algorithm: string;
  fewest_expanded_nodes_algorithm: string;
  shortest_distance_algorithm: string;
}

export interface TournamentRankItem {
  rank: number;
  medal?: 'GOLD' | 'SILVER' | 'BRONZE' | null;
  algorithm: string;
  name: string;
  score: number;
  metric_label: string;
  differential_pct: number;
  nodes_expanded: number;
  execution_time_ms: number;
  path_cost: number;
  path_distance_m: number;
  academic_reasoning: string;
}

export interface AlgorithmTournamentResponse {
  criterion: string;
  winner: TournamentRankItem;
  runner_up?: TournamentRankItem | null;
  third_place?: TournamentRankItem | null;
  leaderboard: TournamentRankItem[];
  academic_summary: string;
}

export interface HeuristicLabDataPoint {
  weight: number;
  nodes_expanded: number;
  nodes_generated: number;
  execution_time_ms: number;
  path_cost: number;
  path_distance_m: number;
  is_optimal: boolean;
  suboptimality_ratio: number;
  theoretical_bound_factor: number;
}

export interface HeuristicLabResponse {
  source: number;
  destination: number;
  optimal_cost: number;
  data_points: HeuristicLabDataPoint[];
  academic_conclusion: string;
}

export interface RouteDiffResponse {
  total_common_edges: number;
  total_added_detour_edges: number;
  total_removed_edges: number;
  common_edge_ids: string[];
  added_detour_edge_ids: string[];
  removed_edge_ids: string[];
  baseline_distance_m: number;
  alternative_distance_m: number;
  delta_distance_m: number;
  baseline_travel_time_s: number;
  alternative_travel_time_s: number;
  delta_travel_time_s: number;
  baseline_cost: number;
  alternative_cost: number;
  delta_cost: number;
  detour_explanation: string;
}

export interface ExperimentRecord {
  id: number;
  timestamp: string;
  name?: string;
  algorithm: string;
  source_node: number;
  destination_node: number;
  cost_objective: string;
  weight: number;
  scenario_version: number;
  scenario_preset?: string | null;
  nodes_expanded: number;
  nodes_generated: number;
  max_frontier_size: number;
  execution_time_ms: number;
  path_distance_m: number;
  path_cost: number;
  travel_time_s: number;
  solution_found: boolean;
  hops_count: number;
  node_path: number[];
  edge_path: string[];
  notes?: string | null;
}

export interface SaveExperimentRequest {
  name?: string;
  algorithm: string;
  source_node: number;
  destination_node: number;
  cost_objective: string;
  weight?: number;
  scenario_version?: number;
  scenario_preset?: string | null;
  nodes_expanded: number;
  nodes_generated: number;
  max_frontier_size: number;
  execution_time_ms: number;
  path_distance_m: number;
  path_cost: number;
  travel_time_s: number;
  solution_found: boolean;
  hops_count: number;
  node_path: number[];
  edge_path: string[];
  notes?: string | null;
}

export interface ExperimentCompareResponse {
  experiment_a: ExperimentRecord;
  experiment_b: ExperimentRecord;
  delta_nodes_expanded: number;
  delta_execution_time_ms: number;
  delta_path_distance_m: number;
  delta_path_cost: number;
  delta_travel_time_s: number;
  summary_verdict: string;
}

export type ComparisonViewFilter = 'BOTH' | 'ORIGINAL' | 'UPDATED' | 'CHANGED_ONLY' | 'NONE';

export interface RouteComparisonOverlay {
  baselineExperimentId?: number | null;
  baselineName: string;
  baselineAlgorithm: string;
  baselineScenarioVersion: number;
  baselineNodePath: number[];
  baselineEdgePath: string[];
  baselineDistanceM: number;
  baselineTravelTimeS: number;
  baselineCost: number;

  updatedExperimentId?: number | null;
  updatedName: string;
  updatedAlgorithm: string;
  updatedScenarioVersion: number;
  updatedNodePath: number[];
  updatedEdgePath: string[];
  updatedDistanceM: number;
  updatedTravelTimeS: number;
  updatedCost: number;

  commonEdgeIds: string[];
  removedEdgeIds: string[];
  addedDetourEdgeIds: string[];

  viewFilter: ComparisonViewFilter;
}


