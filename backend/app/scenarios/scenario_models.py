from enum import Enum
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field

class TrafficLevel(str, Enum):
    FREE_FLOW = "FREE_FLOW"
    MODERATE = "MODERATE"
    HEAVY = "HEAVY"
    SEVERE = "SEVERE"

DEFAULT_TRAFFIC_MULTIPLIERS: Dict[TrafficLevel, float] = {
    TrafficLevel.FREE_FLOW: 1.0,
    TrafficLevel.MODERATE: 1.5,
    TrafficLevel.HEAVY: 2.5,
    TrafficLevel.SEVERE: 4.0
}

class BoundingBox(BaseModel):
    min_lat: float = Field(..., description="Minimum latitude (South)")
    min_lon: float = Field(..., description="Minimum longitude (West)")
    max_lat: float = Field(..., description="Maximum latitude (North)")
    max_lon: float = Field(..., description="Maximum longitude (East)")

class TrafficUpdateRequest(BaseModel):
    edge_ids: Optional[List[str]] = Field(None, description="Specific edge IDs to update (e.g. ['u_v_0'])")
    traffic_level: Optional[TrafficLevel] = Field(None, description="Predefined traffic level")
    custom_multiplier: Optional[float] = Field(None, ge=1.0, le=10.0, description="Custom multiplier >= 1.0")
    area_bbox: Optional[BoundingBox] = Field(None, description="Bounding box to update all intersecting edges")
    road_names: Optional[List[str]] = Field(None, description="Road names or keywords to update")

class RoadClosureRequest(BaseModel):
    edge_ids: List[str] = Field(..., min_items=1, description="Edge IDs to block or unblock")
    is_blocked: bool = Field(True, description="True to block edge, False to unblock")
    both_directions: bool = Field(False, description="If True, also block/unblock reverse edges between endpoints")

class ResetRequest(BaseModel):
    edge_ids: Optional[List[str]] = Field(None, description="Specific edge IDs to reset. If None/empty, resets entire graph.")

class RestoreRequest(BaseModel):
    target_version: int = Field(..., ge=0, description="Revision version to restore")

class ScenarioRevision(BaseModel):
    version: int
    scenario_id: str
    timestamp: str
    description: str
    changed_edges_count: int
    blocked_edges_count: int

class ScenarioCurrentResponse(BaseModel):
    scenario_id: str
    version: int
    active_preset: Optional[str] = None
    modified_edges_count: int
    blocked_edges_count: int
    modified_edges: Dict[str, Dict[str, Any]]
    multipliers_config: Dict[str, float]

class PresetScenarioInfo(BaseModel):
    id: str
    name: str
    description: str
    traffic_level: Optional[TrafficLevel] = None
    closure_count: int = 0
    affected_roads: List[str] = Field(default_factory=list)

class ApplyPresetRequest(BaseModel):
    preset_id: str = Field(..., description="Unique ID of preset demonstration scenario")

class WaterloggingRequest(BaseModel):
    center_lat: float = Field(..., description="Latitude of waterlogging epicenter")
    center_lon: float = Field(..., description="Longitude of waterlogging epicenter")
    core_radius_meters: float = Field(120.0, ge=20.0, le=600.0, description="Radius where deep water blocks roads")
    buffer_radius_meters: float = Field(300.0, ge=50.0, le=1200.0, description="Outer radius experiencing heavy rain/spillover slowdown")
    buffer_traffic_level: TrafficLevel = Field(TrafficLevel.HEAVY, description="Traffic slowdown level in surrounding buffer zone")

