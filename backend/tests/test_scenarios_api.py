import pytest
from app.api.routes_scenarios import (
    get_current_scenario,
    apply_traffic,
    apply_closure,
    reset_scenario,
    get_scenario_history,
    restore_scenario_version,
    get_scenario_presets,
    apply_scenario_preset,
    apply_waterlogging_scenario
)
from app.scenarios.scenario_models import (
    TrafficUpdateRequest,
    RoadClosureRequest,
    ResetRequest,
    RestoreRequest,
    ApplyPresetRequest,
    WaterloggingRequest,
    TrafficLevel
)
from app.scenarios.scenario_manager import scenario_manager

@pytest.fixture(autouse=True)
def clean_state():
    scenario_manager.reset()
    yield
    scenario_manager.reset()

def test_api_get_current_scenario():
    data = get_current_scenario()
    assert "scenario_id" in data
    assert "version" in data
    assert "modified_edges" in data
    assert "multipliers_config" in data

def test_api_traffic_update():
    all_edges = list(scenario_manager.engine.edges_dict.keys())
    target = all_edges[0]

    req = TrafficUpdateRequest(edge_ids=[target], traffic_level=TrafficLevel.HEAVY)
    res = apply_traffic(req)
    assert res["success"] is True
    assert res["updated_count"] == 1
    assert target in res["current_state"]["modified_edges"]

def test_api_road_closure():
    all_edges = list(scenario_manager.engine.edges_dict.keys())
    target = all_edges[1]

    req = RoadClosureRequest(edge_ids=[target], is_blocked=True, both_directions=False)
    res = apply_closure(req)
    assert res["success"] is True
    assert res["current_state"]["blocked_edges_count"] >= 1

def test_api_reset():
    all_edges = list(scenario_manager.engine.edges_dict.keys())
    target = all_edges[2]
    apply_traffic(TrafficUpdateRequest(edge_ids=[target], traffic_level=TrafficLevel.SEVERE))

    res = reset_scenario(ResetRequest())
    assert res["success"] is True
    assert res["current_state"]["modified_edges_count"] == 0

def test_api_presets():
    presets = get_scenario_presets()
    assert len(presets) == 9

    res_apply = apply_scenario_preset(ApplyPresetRequest(preset_id="preset_moderate"))
    assert res_apply["success"] is True
    assert res_apply["preset_id"] == "preset_moderate"

    res_wl_preset = apply_scenario_preset(ApplyPresetRequest(preset_id="preset_waterlogging"))
    assert res_wl_preset["success"] is True
    assert res_wl_preset["current_state"]["blocked_edges_count"] > 0

def test_api_waterlogging():
    res = apply_waterlogging_scenario(
        WaterloggingRequest(
            center_lat=23.7460,
            center_lon=90.3755,
            core_radius_meters=120.0,
            buffer_radius_meters=300.0,
            buffer_traffic_level=TrafficLevel.HEAVY,
        )
    )
    assert res["success"] is True
    assert res["blocked_count"] > 0
    assert res["slowed_count"] > 0
    assert res["current_state"]["blocked_edges_count"] == res["blocked_count"]

def test_api_history_and_restore():
    all_edges = list(scenario_manager.engine.edges_dict.keys())
    target = all_edges[3]

    res1 = apply_traffic(TrafficUpdateRequest(edge_ids=[target], traffic_level=TrafficLevel.MODERATE))
    v1 = res1["current_state"]["version"]

    res2 = apply_closure(RoadClosureRequest(edge_ids=[target], is_blocked=True))
    v2 = res2["current_state"]["version"]

    hist = get_scenario_history()
    assert len(hist) >= 2

    res_restore = restore_scenario_version(RestoreRequest(target_version=v1))
    assert res_restore["success"] is True
