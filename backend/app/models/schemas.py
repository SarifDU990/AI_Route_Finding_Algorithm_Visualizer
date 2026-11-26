from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List, Union
from app.core.cost_model import CostObjective

class HealthCheckResponse(BaseModel):
    status: str = Field(default="ok", description="Status indicator")
    app_name: str = Field(description="Name of the application")
    version: str = Field(description="Application version")
    timestamp: str = Field(description="ISO timestamp of the health check")
    active_area: str = Field(description="Current primary study area")
    environment: Dict[str, Any] = Field(default_factory=dict, description="System diagnostics")

# ----------------- Road Network Models -----------------

class BoundingBox(BaseModel):
    south: float
    west: float
    north: float
    east: float

class GraphStatistics(BaseModel):
    total_nodes: int
    total_directed_edges: int
    parallel_edges_count: int
    oneway_edges_count: int
    twoway_edges_count: int
    total_road_length_meters: float
    total_road_length_km: float
    weakly_connected_components: int
    strongly_connected_components: int
    largest_scc_nodes: int
    largest_scc_edges: int
    avg_node_degree: float
    bounding_box: BoundingBox
    crs: str

class GraphMetadataResponse(BaseModel):
    study_area: str
    city: str
    country: str
    extraction_date: str
    source: str
    center: Dict[str, float]
    statistics: GraphStatistics

class NodeModel(BaseModel):
    id: int
    lat: float
    lon: float
    street_count: int
    degree: Optional[int] = 0

class EdgeModel(BaseModel):
    id: str
    u: int
    v: int
    key: int
    name: Optional[str] = "Unnamed Road"
    road_type: str
    length: float
    oneway: bool
    base_speed_kph: float
    base_travel_time: float
    lanes: Optional[Union[str, int]] = None
    maxspeed: Optional[Union[str, float]] = None
    is_blocked: bool = False
    traffic_level: str = "FREE_FLOW"
    traffic_multiplier: float = 1.0

class NodesListResponse(BaseModel):
    total: int
    nodes: List[NodeModel]

class EdgesListResponse(BaseModel):
    total: int
    edges: List[EdgeModel]

# ----------------- Spatial Snapping Models -----------------

class SnapRequest(BaseModel):
    lat: float = Field(..., description="Latitude coordinate to snap")
    lon: float = Field(..., description="Longitude coordinate to snap")
    max_distance_meters: Optional[float] = Field(
        default=1000.0,
        ge=10.0,
        le=10000.0,
        description="Maximum allowable snapping distance in meters"
    )

class SnapResponse(BaseModel):
    snapped_node_id: int = Field(..., description="Unique OSM identifier of nearest intersection node")
    node_lat: float = Field(..., description="Latitude of the snapped node")
    node_lon: float = Field(..., description="Longitude of the snapped node")
    snapping_distance_meters: float = Field(..., description="Projected planar distance in meters")
    haversine_distance_meters: float = Field(..., description="Geodesic great-circle distance in meters")
    original_lat: float = Field(..., description="Original requested latitude")
    original_lon: float = Field(..., description="Original requested longitude")

# ----------------- Directed Neighbor Traversal Models -----------------

class NeighborEdgeInfo(BaseModel):
    edge_id: str
    target_node_id: int
    key: int
    name: str
    road_type: str
    length: float
    base_speed_kph: float
    base_travel_time: float
    oneway: bool
    is_blocked: bool
    cost: float

class NodeNeighborsResponse(BaseModel):
    source_node_id: int
    total_outgoing_edges: int
    outgoing_edges: List[NeighborEdgeInfo]

class GraphEngineHealthResponse(BaseModel):
    status: str
    area: str
    total_nodes: int
    total_edges: int
    spatial_index_ready: bool
    crs: str
    repeated_uv_pairs_count: int

# GeoJSON Schemas
class GeoJSONGeometry(BaseModel):
    type: str
    coordinates: Any

class GeoJSONFeature(BaseModel):
    type: str = "Feature"
    id: Optional[str] = None
    geometry: GeoJSONGeometry
    properties: Dict[str, Any]

class GeoJSONFeatureCollection(BaseModel):
    type: str = "FeatureCollection"
    features: List[GeoJSONFeature]

# ============================================================================
# Phase 4: Search Algorithms Schemas
# ============================================================================

class AlgorithmRunRequest(BaseModel):
    source_node_id: int = Field(..., description="Starting intersection node ID")
    destination_node_id: int = Field(..., description="Target intersection node ID")
    algorithm: str = Field(..., description="Algorithm ID: BFS, DFS, UCS, IDS, ASTAR, WEIGHTED_ASTAR")
    cost_objective: CostObjective = Field(default=CostObjective.DISTANCE, description="DISTANCE, TIME, or GENERALIZED")
    weight: Optional[float] = Field(default=1.5, ge=1.0, description="Heuristic weight factor for Weighted A* (>= 1.0)")
    max_depth: Optional[int] = Field(default=100, ge=1, le=1000, description="Maximum depth limit for IDS")
    max_events: Optional[int] = Field(default=10000, ge=100, le=50000, description="Maximum events in execution trace")

class SearchEventModel(BaseModel):
    step: int
    event_type: str
    node_id: int
    neighbor_id: Optional[int] = None
    edge_id: Optional[str] = None
    g_cost: Optional[float] = None
    f_cost: Optional[float] = None
    depth: Optional[int] = None
    frontier_size: int = 0

class SearchMetricsModel(BaseModel):
    nodes_discovered: int
    unique_nodes_visited: int
    nodes_expanded: int
    edges_examined: int
    nodes_generated: int
    revisit_count: int
    max_frontier_size: int
    execution_time_ms: float
    path_length_meters: float
    path_travel_time_seconds: float
    objective_cost: float
    solution_found: bool
    completeness_status: str
    optimality_guarantee: str
    optimality_bound_factor: Optional[float] = None

class AlgorithmRunResponse(BaseModel):
    algorithm: str
    source: int
    destination: int
    cost_objective: str
    solution_found: bool
    node_path: List[int]
    edge_path: List[str]
    total_distance_meters: float
    total_travel_time_seconds: float
    total_objective_cost: float
    metrics: SearchMetricsModel
    events: List[SearchEventModel]
    execution_status: str

class AlgorithmInfoModel(BaseModel):
    id: str
    name: str
    category: str
    frontier_type: str
    time_complexity: str
    space_complexity: str
    completeness: str
    optimality: str
    description: str

# ============================================================================
# Phase 7: Multi-Algorithm Comparison, Tournament, Heuristic Lab & Experiments
# ============================================================================

class AlgorithmComparisonRequest(BaseModel):
    source_node_id: int
    destination_node_id: int
    cost_objective: CostObjective = CostObjective.DISTANCE
    algorithms: Optional[List[str]] = None
    weight: Optional[float] = 1.5

class AlgorithmComparisonSummaryItem(BaseModel):
    algorithm: str
    name: str
    category: str
    solution_found: bool
    nodes_expanded: int
    nodes_generated: int
    unique_nodes_visited: int
    max_frontier_size: int
    execution_time_ms: float
    path_distance_m: float
    path_travel_time_s: float
    path_cost: float
    hops_count: int
    optimality: str
    node_path: List[int]
    edge_path: List[str]

class AlgorithmComparisonResponse(BaseModel):
    source: int
    destination: int
    cost_objective: str
    results: List[AlgorithmComparisonSummaryItem]
    best_cost_algorithm: str
    fastest_algorithm: str
    fewest_expanded_nodes_algorithm: str
    shortest_distance_algorithm: str

class TournamentRankItem(BaseModel):
    rank: int
    medal: Optional[str] = None
    algorithm: str
    name: str
    score: float
    metric_label: str
    differential_pct: float
    nodes_expanded: int
    execution_time_ms: float
    path_cost: float
    path_distance_m: float
    academic_reasoning: str

class AlgorithmTournamentRequest(BaseModel):
    source_node_id: int
    destination_node_id: int
    cost_objective: CostObjective = CostObjective.DISTANCE
    criterion: str = "cost" # "cost", "time", "nodes_expanded", "distance"

class AlgorithmTournamentResponse(BaseModel):
    criterion: str
    winner: TournamentRankItem
    runner_up: Optional[TournamentRankItem] = None
    third_place: Optional[TournamentRankItem] = None
    leaderboard: List[TournamentRankItem]
    academic_summary: str

class HeuristicLabRequest(BaseModel):
    source_node_id: int
    destination_node_id: int
    cost_objective: CostObjective = CostObjective.DISTANCE
    weights: Optional[List[float]] = [1.0, 1.25, 1.5, 2.0, 3.0, 5.0]

class HeuristicLabDataPoint(BaseModel):
    weight: float
    nodes_expanded: int
    nodes_generated: int
    execution_time_ms: float
    path_cost: float
    path_distance_m: float
    is_optimal: bool
    suboptimality_ratio: float
    theoretical_bound_factor: float

class HeuristicLabResponse(BaseModel):
    source: int
    destination: int
    optimal_cost: float
    data_points: List[HeuristicLabDataPoint]
    academic_conclusion: str

class RouteDiffRequest(BaseModel):
    baseline_edge_path: List[str]
    alternative_edge_path: List[str]
    baseline_algorithm: Optional[str] = "UCS"
    alternative_algorithm: Optional[str] = "UCS"

class RouteDiffResponse(BaseModel):
    total_common_edges: int
    total_added_detour_edges: int
    total_removed_edges: int
    common_edge_ids: List[str]
    added_detour_edge_ids: List[str]
    removed_edge_ids: List[str]
    baseline_distance_m: float
    alternative_distance_m: float
    delta_distance_m: float
    baseline_travel_time_s: float
    alternative_travel_time_s: float
    delta_travel_time_s: float
    baseline_cost: float
    alternative_cost: float
    delta_cost: float
    detour_explanation: str

class ExperimentRecordModel(BaseModel):
    id: int
    timestamp: str
    name: Optional[str] = None
    algorithm: str
    source_node: int
    destination_node: int
    cost_objective: str
    weight: float
    scenario_version: int
    scenario_preset: Optional[str] = None
    nodes_expanded: int
    nodes_generated: int
    max_frontier_size: int
    execution_time_ms: float
    path_distance_m: float
    path_cost: float
    travel_time_s: float
    solution_found: bool
    hops_count: int
    node_path: List[int]
    edge_path: List[str]
    notes: Optional[str] = None

class SaveExperimentRequest(BaseModel):
    name: Optional[str] = None
    algorithm: str
    source_node: int
    destination_node: int
    cost_objective: str
    weight: Optional[float] = 1.0
    scenario_version: Optional[int] = 0
    scenario_preset: Optional[str] = None
    nodes_expanded: int
    nodes_generated: int
    max_frontier_size: int
    execution_time_ms: float
    path_distance_m: float
    path_cost: float
    travel_time_s: float
    solution_found: bool
    hops_count: int
    node_path: List[int]
    edge_path: List[str]
    notes: Optional[str] = None

class ExperimentCompareRequest(BaseModel):
    experiment_id_a: int
    experiment_id_b: int

class ExperimentCompareResponse(BaseModel):
    experiment_a: ExperimentRecordModel
    experiment_b: ExperimentRecordModel
    delta_nodes_expanded: int
    delta_execution_time_ms: float
    delta_path_distance_m: float
    delta_path_cost: float
    delta_travel_time_s: float
    summary_verdict: str

