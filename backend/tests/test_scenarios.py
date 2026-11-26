import pytest
from app.core.graph_engine import graph_engine
from app.core.cost_model import CostObjective, EdgeCostCalculator
from app.scenarios.scenario_manager import ScenarioManager
from app.scenarios.scenario_models import (
    TrafficLevel,
    DEFAULT_TRAFFIC_MULTIPLIERS,
    BoundingBox,
    TrafficUpdateRequest,
    RoadClosureRequest
)
from app.algorithms import (
    BreadthFirstSearch,
    DepthFirstSearch,
    UniformCostSearch,
    IterativeDeepeningSearch,
    AStarSearch,
    WeightedAStarSearch
)

SOURCE_NODE = 12633560757
DEST_NODE = 4957614023

@pytest.fixture(scope="module")
def setup_engine():
    if not graph_engine.is_ready:
        graph_engine.initialize()
    mgr = ScenarioManager.get_instance()
    mgr.reset()
    return mgr

@pytest.fixture(autouse=True)
def clean_scenario_state(setup_engine):
    """Ensures each test starts with a clean baseline graph."""
    setup_engine.reset()
    yield
    setup_engine.reset()

# 1. Multipliers and Effective Speed Calculations
def test_traffic_multipliers_and_effective_speed(setup_engine):
    mgr = setup_engine
    assert mgr.multipliers_config[TrafficLevel.FREE_FLOW] == 1.0
    assert mgr.multipliers_config[TrafficLevel.MODERATE] == 1.5
    assert mgr.multipliers_config[TrafficLevel.HEAVY] == 2.5
    assert mgr.multipliers_config[TrafficLevel.SEVERE] == 4.0

    sample_edge_id = list(mgr.engine.edges_dict.keys())[0]
    edge = mgr.engine.edges_dict[sample_edge_id]
    base_speed = float(edge.get("base_speed_kph", 20.0))

    # Apply Heavy Traffic (2.5x)
    res = mgr.apply_traffic(edge_ids=[sample_edge_id], traffic_level=TrafficLevel.HEAVY)
    assert res["success"] is True
    assert sample_edge_id in mgr.modified_edges

    modified = mgr.engine.edges_dict[sample_edge_id]
    assert modified["traffic_multiplier"] == 2.5
    assert modified["traffic_level"] == TrafficLevel.HEAVY.value
    expected_eff_speed = round(base_speed / 2.5, 2)
    assert modified["effective_speed_kph"] == expected_eff_speed

# 2. Distance Invariance Under Traffic Congestion
def test_distance_invariance_under_traffic(setup_engine):
    mgr = setup_engine
    sample_edge_id = list(mgr.engine.edges_dict.keys())[0]
    edge = mgr.engine.edges_dict[sample_edge_id]

    base_dist = EdgeCostCalculator.calculate_cost(edge, CostObjective.DISTANCE)
    base_time = EdgeCostCalculator.calculate_cost(edge, CostObjective.TIME)

    # Congest edge with Severe Traffic (4.0x)
    mgr.apply_traffic(edge_ids=[sample_edge_id], traffic_level=TrafficLevel.SEVERE)

    congested_dist = EdgeCostCalculator.calculate_cost(edge, CostObjective.DISTANCE)
    congested_time = EdgeCostCalculator.calculate_cost(edge, CostObjective.TIME)

    # Distance must remain strictly unchanged
    assert congested_dist == base_dist
    # Travel time must increase substantially (~4x)
    assert congested_time > base_time
    assert pytest.approx(congested_time, rel=0.1) == base_time * 4.0

# 3. Road-Level Traffic Assignment (Single, Multiple, Bounding Box, Road Names)
def test_road_level_traffic_controls(setup_engine):
    mgr = setup_engine
    all_edges = list(mgr.engine.edges_dict.keys())
    edge_subset = all_edges[:5]

    # Multi-edge assignment
    res = mgr.apply_traffic(edge_ids=edge_subset, traffic_level=TrafficLevel.MODERATE)
    assert res["success"] is True
    assert res["updated_count"] == 5
    for eid in edge_subset:
        assert mgr.engine.edges_dict[eid]["traffic_multiplier"] == 1.5

    # Bounding Box assignment
    bbox = BoundingBox(min_lat=23.740, min_lon=90.370, max_lat=23.750, max_lon=90.380)
    res_bbox = mgr.apply_traffic(area_bbox=bbox, traffic_level=TrafficLevel.HEAVY)
    assert res_bbox["success"] is True
    assert res_bbox["updated_count"] > 0

    # Road name keyword assignment
    res_name = mgr.apply_traffic(road_names=["mirpur", "মিরপুর"], custom_multiplier=3.0)
    assert res_name["success"] is True
    assert res_name["updated_count"] > 0

# 4. Road Closure Simulation (Single, Multi, Unblock)
def test_road_closure_simulation(setup_engine):
    mgr = setup_engine
    sample_edge_id = list(mgr.engine.edges_dict.keys())[0]
    edge = mgr.engine.edges_dict[sample_edge_id]

    # Block single edge
    res_block = mgr.apply_closure(edge_ids=[sample_edge_id], is_blocked=True)
    assert res_block["success"] is True
    assert edge["is_blocked"] is True

    # Cost under any objective must be infinity
    assert EdgeCostCalculator.calculate_cost(edge, CostObjective.DISTANCE) == float("inf")
    assert EdgeCostCalculator.calculate_cost(edge, CostObjective.TIME) == float("inf")

    # Unblock
    res_unblock = mgr.apply_closure(edge_ids=[sample_edge_id], is_blocked=False)
    assert res_unblock["success"] is True
    assert edge["is_blocked"] is False
    assert EdgeCostCalculator.calculate_cost(edge, CostObjective.DISTANCE) < float("inf")

# 5. One-Way Directionality and Reverse-Edge Independence
def test_directionality_closure_independence(setup_engine):
    mgr = setup_engine
    # Find a two-way pair (u -> v and v -> u)
    found_pair = None
    for edge in mgr.engine.edges_dict.values():
        u, v = edge["u"], edge["v"]
        rev_edges = mgr.engine.parallel_edges_map.get((v, u), [])
        if rev_edges:
            found_pair = (edge["id"], rev_edges[0]["id"])
            break

    assert found_pair is not None, "Should find at least one reversible road pair"
    fwd_id, rev_id = found_pair

    # Block forward only (both_directions=False)
    mgr.apply_closure(edge_ids=[fwd_id], is_blocked=True, both_directions=False)
    assert mgr.engine.edges_dict[fwd_id]["is_blocked"] is True
    assert mgr.engine.edges_dict[rev_id]["is_blocked"] is False

    # Block with both_directions=True
    mgr.apply_closure(edge_ids=[fwd_id], is_blocked=True, both_directions=True)
    assert mgr.engine.edges_dict[fwd_id]["is_blocked"] is True
    assert mgr.engine.edges_dict[rev_id]["is_blocked"] is True

# 6. Reset Functionality (Selective & Full)
def test_reset_functionality(setup_engine):
    mgr = setup_engine
    sample_edges = list(mgr.engine.edges_dict.keys())[:3]

    mgr.apply_traffic(edge_ids=[sample_edges[0]], traffic_level=TrafficLevel.SEVERE)
    mgr.apply_closure(edge_ids=[sample_edges[1]], is_blocked=True)

    assert len(mgr.modified_edges) == 2

    # Reset single edge
    mgr.reset(edge_ids=[sample_edges[0]])
    assert sample_edges[0] not in mgr.modified_edges
    assert mgr.engine.edges_dict[sample_edges[0]]["traffic_multiplier"] == 1.0
    assert len(mgr.modified_edges) == 1

    # Full reset
    mgr.reset()
    assert len(mgr.modified_edges) == 0
    assert mgr.engine.edges_dict[sample_edges[1]]["is_blocked"] is False

# 7. Versioning and Reversible History Restoration
def test_versioning_and_history_restore(setup_engine):
    mgr = setup_engine
    sample_edge_id = list(mgr.engine.edges_dict.keys())[0]
    initial_ver = mgr.version

    # Step 1: Apply traffic
    mgr.apply_traffic(edge_ids=[sample_edge_id], traffic_level=TrafficLevel.MODERATE)
    ver_1 = mgr.version
    assert ver_1 > initial_ver

    # Step 2: Apply closure
    mgr.apply_closure(edge_ids=[sample_edge_id], is_blocked=True)
    ver_2 = mgr.version
    assert ver_2 > ver_1

    # Restore back to ver_1
    res_restore = mgr.restore_version(target_version=ver_1)
    assert res_restore["success"] is True
    assert mgr.engine.edges_dict[sample_edge_id]["traffic_multiplier"] == 1.5
    assert mgr.engine.edges_dict[sample_edge_id]["is_blocked"] is False

# 8. All 9 Deterministic Demonstration Presets
def test_demonstration_presets(setup_engine):
    mgr = setup_engine
    presets = mgr.get_presets()
    assert len(presets) == 9

    preset_ids = [p.id for p in presets]
    assert "preset_normal" in preset_ids
    assert "preset_moderate" in preset_ids
    assert "preset_heavy" in preset_ids
    assert "preset_severe" in preset_ids
    assert "preset_single_closure" in preset_ids
    assert "preset_multi_closure" in preset_ids
    assert "preset_combined" in preset_ids
    assert "preset_disconnection" in preset_ids
    assert "preset_waterlogging" in preset_ids

    for pid in preset_ids:
        res = mgr.apply_preset(pid)
        assert res["success"] is True
        assert mgr.active_preset == pid

# 9. Search Algorithms Under Scenarios: Congestion & Rerouting
def test_search_rerouting_under_closure(setup_engine):
    mgr = setup_engine
    astar = AStarSearch()

    # Step 1: Find baseline shortest path
    res_base = astar.run(mgr.engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.DISTANCE)
    assert res_base.solution_found is True
    base_dist = res_base.total_distance_meters
    base_edge_path = list(res_base.edge_path)
    assert len(base_edge_path) > 0

    # Step 2: Block a key edge along the chosen baseline path
    block_target = base_edge_path[len(base_edge_path) // 2]
    mgr.apply_closure(edge_ids=[block_target], is_blocked=True)

    # Step 3: Run search again
    res_detour = astar.run(mgr.engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.DISTANCE)
    if res_detour.solution_found:
        # Detour route must NOT contain the blocked edge
        assert block_target not in res_detour.edge_path
        # Detour distance is >= base distance
        assert res_detour.total_distance_meters >= base_dist

# 10. Search Algorithms Under Preset 8 (Graceful No-Route Failure)
def test_graceful_failure_under_no_route(setup_engine):
    mgr = setup_engine
    # Apply Preset 8: No-Route Disconnection
    mgr.apply_preset("preset_disconnection")

    algorithms = [
        BreadthFirstSearch(),
        DepthFirstSearch(),
        UniformCostSearch(),
        IterativeDeepeningSearch(),
        AStarSearch(),
        WeightedAStarSearch()
    ]

    for algo in algorithms:
        res = algo.run(mgr.engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.DISTANCE)
        # All algorithms must terminate cleanly without throwing exceptions
        assert res.solution_found is False
        assert len(res.node_path) == 0
        assert len(res.edge_path) == 0
        assert res.total_distance_meters == 0.0

# 11. Heavy Rain & Waterlogging: Flooded Core Blocked + Buffer Slowed + Dynamic Detour
def test_waterlogging_simulation_and_detour(setup_engine):
    mgr = setup_engine
    astar = AStarSearch()

    res_base = astar.run(mgr.engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.TIME)
    assert res_base.solution_found is True
    base_time = res_base.total_travel_time_seconds

    # Apply waterlogging at central Dhanmondi pocket between source and destination
    res_wl = mgr.apply_waterlogging(
        center_lat=23.7460,
        center_lon=90.3755,
        core_radius_meters=120.0,
        buffer_radius_meters=300.0,
        buffer_traffic_level=TrafficLevel.HEAVY,
    )
    assert res_wl["success"] is True
    assert res_wl["blocked_count"] > 0
    assert res_wl["slowed_count"] > 0

    blocked_edges = {
        eid for eid, m in mgr.modified_edges.items() if m.get("is_blocked")
    }
    res_detour = astar.run(mgr.engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.TIME)
    assert res_detour.solution_found is True
    assert all(eid not in blocked_edges for eid in res_detour.edge_path)
    assert res_detour.total_travel_time_seconds >= base_time

    # If waterlogging directly submerges the origin, search handles disconnection gracefully
    src_node = mgr.engine.get_node(SOURCE_NODE)
    mgr.apply_waterlogging(center_lat=src_node["lat"], center_lon=src_node["lon"], core_radius_meters=120.0)
    res_cut = astar.run(mgr.engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.TIME)
    assert res_cut.solution_found is False
    assert len(res_cut.edge_path) == 0

