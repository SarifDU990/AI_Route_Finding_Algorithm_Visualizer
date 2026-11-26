from fastapi import APIRouter, HTTPException, Query
from typing import Dict, List, Any
from app.scenarios.scenario_manager import scenario_manager
from app.scenarios.scenario_models import (
    TrafficUpdateRequest,
    RoadClosureRequest,
    ResetRequest,
    RestoreRequest,
    ScenarioCurrentResponse,
    PresetScenarioInfo,
    ApplyPresetRequest,
    WaterloggingRequest
)

router = APIRouter(prefix="/scenarios", tags=["Environmental Constraints & Traffic Simulation"])

@router.get("/current", response_model=ScenarioCurrentResponse)
def get_current_scenario():
    """
    Returns the active environmental scenario state, revision version,
    and all mutated edge attributes (traffic levels, multipliers, closures).
    """
    return scenario_manager.get_current_state()

@router.post("/traffic")
def apply_traffic(request: TrafficUpdateRequest):
    """
    Dynamically applies traffic congestion levels or custom multipliers
    to specified road segments, geographical bounding boxes, or road names.
    """
    res = scenario_manager.apply_traffic(
        edge_ids=request.edge_ids,
        traffic_level=request.traffic_level,
        custom_multiplier=request.custom_multiplier,
        area_bbox=request.area_bbox,
        road_names=request.road_names
    )
    if not res.get("success", False) and res.get("updated_count", 0) == 0:
        raise HTTPException(status_code=400, detail=res.get("message", "Traffic update failed."))
    return res

@router.post("/closure")
def apply_closure(request: RoadClosureRequest):
    """
    Dynamically blocks or unblocks directed road segments.
    Preserves one-way directed semantics unless both_directions is explicitly True.
    """
    res = scenario_manager.apply_closure(
        edge_ids=request.edge_ids,
        is_blocked=request.is_blocked,
        both_directions=request.both_directions
    )
    if not res.get("success", False) and res.get("updated_count", 0) == 0:
        raise HTTPException(status_code=400, detail=res.get("message", "Road closure update failed."))
    return res

@router.post("/reset")
def reset_scenario(request: ResetRequest = ResetRequest()):
    """
    Resets specified edges or the entire Dhanmondi road network back
    to baseline Free Flow (1.0x) and zero road closures.
    """
    return scenario_manager.reset(edge_ids=request.edge_ids)

@router.get("/history")
def get_scenario_history():
    """
    Returns the chronological revision history of all graph mutations and presets.
    """
    return scenario_manager.get_history()

@router.post("/restore")
def restore_scenario_version(request: RestoreRequest):
    """
    Reversibly rolls back or fast-forwards the road network to the exact state
    of a previous revision in the history stack.
    """
    res = scenario_manager.restore_version(target_version=request.target_version)
    if not res.get("success", False):
        raise HTTPException(status_code=404, detail=res.get("message", "Revision restore failed."))
    return res

@router.get("/presets", response_model=List[PresetScenarioInfo])
def get_scenario_presets():
    """
    Returns the list of 8 deterministic demonstration scenario presets.
    """
    return scenario_manager.get_presets()

@router.post("/preset")
def apply_scenario_preset(request: ApplyPresetRequest):
    """
    Applies one of the 9 approved deterministic demonstration presets to the road network.
    """
    res = scenario_manager.apply_preset(preset_id=request.preset_id)
    if not res.get("success", False):
        raise HTTPException(status_code=404, detail=res.get("message", f"Preset '{request.preset_id}' not found."))
    return res

@router.post("/waterlogging")
def apply_waterlogging_scenario(request: WaterloggingRequest):
    """
    Simulates sudden heavy rain waterlogging around (center_lat, center_lon):
    blocks submerged core edges and applies congestion slowdown to surrounding roads.
    """
    res = scenario_manager.apply_waterlogging(
        center_lat=request.center_lat,
        center_lon=request.center_lon,
        core_radius_meters=request.core_radius_meters,
        buffer_radius_meters=request.buffer_radius_meters,
        buffer_traffic_level=request.buffer_traffic_level
    )
    if not res.get("success", False):
        raise HTTPException(status_code=400, detail=res.get("message", "Waterlogging update failed."))
    return res

