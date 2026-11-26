import pytest
from typing import Dict, Any, List, Optional, Tuple

from app.core.cost_model import CostObjective
from app.algorithms import (
    BreadthFirstSearch,
    DepthFirstSearch,
    UniformCostSearch,
    IterativeDeepeningSearch,
    AStarSearch,
    WeightedAStarSearch,
    HeuristicCalculator
)

class SyntheticGraphEngine:
    """
    Controlled deterministic synthetic graph engine for algorithmic unit verification.
    Provides identical interfaces to RoadGraphEngine without external data dependencies.
    """
    def __init__(self):
        # Nodes positioned geographically along Dhanmondi latitude/longitude
        self.nodes_dict: Dict[int, Dict[str, Any]] = {
            1: {"id": 1, "lat": 23.7400, "lon": 90.3700, "street_count": 3},
            2: {"id": 2, "lat": 23.7410, "lon": 90.3710, "street_count": 3},
            3: {"id": 3, "lat": 23.7420, "lon": 90.3720, "street_count": 3},
            4: {"id": 4, "lat": 23.7430, "lon": 90.3730, "street_count": 2},
            5: {"id": 5, "lat": 23.7440, "lon": 90.3740, "street_count": 1},
            6: {"id": 6, "lat": 23.7500, "lon": 90.3800, "street_count": 0}, # Disconnected
            7: {"id": 7, "lat": 23.7415, "lon": 90.3715, "street_count": 2}, # Zero cost path node
        }

        # Edges dictionary: edge_id -> attributes
        self.edges_dict: Dict[str, Dict[str, Any]] = {
            # Direct hop 1 -> 4 (1 hop, high cost: 1000m)
            "e_1_4": {
                "id": "e_1_4", "u": 1, "v": 4, "key": 0, "length": 1000.0,
                "base_speed_kph": 30.0, "base_travel_time": 120.0,
                "is_blocked": False, "traffic_multiplier": 1.0
            },
            # Path B segment 1 -> 2 (length: 100m)
            "e_1_2": {
                "id": "e_1_2", "u": 1, "v": 2, "key": 0, "length": 100.0,
                "base_speed_kph": 30.0, "base_travel_time": 12.0,
                "is_blocked": False, "traffic_multiplier": 1.0
            },
            # Path B segment 2 -> 3 (Parallel Edge A - CHEAP: 100m)
            "e_2_3_cheap": {
                "id": "e_2_3_cheap", "u": 2, "v": 3, "key": 0, "length": 100.0,
                "base_speed_kph": 30.0, "base_travel_time": 12.0,
                "is_blocked": False, "traffic_multiplier": 1.0
            },
            # Path B segment 2 -> 3 (Parallel Edge B - EXPENSIVE: 500m)
            "e_2_3_expensive": {
                "id": "e_2_3_expensive", "u": 2, "v": 3, "key": 1, "length": 500.0,
                "base_speed_kph": 30.0, "base_travel_time": 60.0,
                "is_blocked": False, "traffic_multiplier": 1.0
            },
            # Path B segment 3 -> 4 (length: 100m)
            "e_3_4": {
                "id": "e_3_4", "u": 3, "v": 4, "key": 0, "length": 100.0,
                "base_speed_kph": 30.0, "base_travel_time": 12.0,
                "is_blocked": False, "traffic_multiplier": 1.0
            },
            # Blocked shortcut 1 -> 3
            "e_1_3_blocked": {
                "id": "e_1_3_blocked", "u": 1, "v": 3, "key": 0, "length": 50.0,
                "base_speed_kph": 30.0, "base_travel_time": 6.0,
                "is_blocked": True, "traffic_multiplier": 1.0
            },
            # One-way road from 4 -> 5 (no path 5 -> 4)
            "e_4_5_oneway": {
                "id": "e_4_5_oneway", "u": 4, "v": 5, "key": 0, "length": 200.0,
                "base_speed_kph": 30.0, "base_travel_time": 24.0,
                "is_blocked": False, "traffic_multiplier": 1.0
            },
            # Zero-cost edge 1 -> 7 (length: 0.0m)
            "e_1_7_zero": {
                "id": "e_1_7_zero", "u": 1, "v": 7, "key": 0, "length": 0.0,
                "base_speed_kph": 30.0, "base_travel_time": 0.0,
                "is_blocked": False, "traffic_multiplier": 1.0
            }
        }

        # Outgoing adjacency mapping
        self.adjacency: Dict[int, List[str]] = {
            1: ["e_1_4", "e_1_2", "e_1_3_blocked", "e_1_7_zero"],
            2: ["e_2_3_cheap", "e_2_3_expensive"],
            3: ["e_3_4"],
            4: ["e_4_5_oneway"],
            5: [],
            6: [],
            7: []
        }

    def get_node(self, node_id: int) -> Optional[Dict[str, Any]]:
        return self.nodes_dict.get(node_id)

    def get_edge(self, edge_id: str) -> Optional[Dict[str, Any]]:
        return self.edges_dict.get(edge_id)

    def get_neighbors(self, node_id: int, objective: CostObjective = CostObjective.DISTANCE) -> List[Dict[str, Any]]:
        result = []
        for eid in self.adjacency.get(node_id, []):
            edge = self.edges_dict[eid]
            is_blocked = edge.get("is_blocked", False)
            if is_blocked:
                cost = float("inf")
            elif objective == CostObjective.DISTANCE:
                cost = edge["length"]
            elif objective == CostObjective.TIME:
                cost = edge["base_travel_time"] * edge.get("traffic_multiplier", 1.0)
            else:
                cost = edge["length"] + edge["base_travel_time"]

            result.append({
                "edge_id": eid,
                "target_node_id": edge["v"],
                "length": edge["length"],
                "base_travel_time": edge["base_travel_time"],
                "cost": cost,
                "is_blocked": is_blocked,
                "traffic_multiplier": edge.get("traffic_multiplier", 1.0)
            })
        return result

@pytest.fixture
def syn_graph():
    return SyntheticGraphEngine()

# ============================================================================
# 1. Source equals destination
# ============================================================================
def test_case_source_equals_destination(syn_graph):
    algos = [
        BreadthFirstSearch(),
        DepthFirstSearch(),
        UniformCostSearch(),
        IterativeDeepeningSearch(),
        AStarSearch(),
        WeightedAStarSearch()
    ]
    for algo in algos:
        res = algo.run(syn_graph, source=1, destination=1)
        assert res.solution_found is True
        assert res.node_path == [1]
        assert res.edge_path == []
        assert res.total_distance_meters == 0.0
        assert res.total_objective_cost == 0.0

# ============================================================================
# 2. Direct connection vs multi-path (BFS vs UCS/A* trade-off)
# ============================================================================
def test_case_bfs_minimum_hops(syn_graph):
    # BFS must choose 1-hop path [1, 4] over 3-hop path [1, 2, 3, 4]
    bfs = BreadthFirstSearch()
    res = bfs.run(syn_graph, source=1, destination=4)
    assert res.solution_found is True
    assert res.node_path == [1, 4]
    assert res.edge_path == ["e_1_4"]
    assert res.total_distance_meters == 1000.0

def test_case_ucs_cost_optimality(syn_graph):
    # UCS must choose 3-hop path [1, 2, 3, 4] (300m) over 1-hop path [1, 4] (1000m)
    ucs = UniformCostSearch()
    res = ucs.run(syn_graph, source=1, destination=4, objective=CostObjective.DISTANCE)
    assert res.solution_found is True
    assert res.node_path == [1, 2, 3, 4]
    assert res.total_distance_meters == 300.0
    assert res.total_objective_cost == 300.0

def test_case_astar_cost_optimality(syn_graph):
    # A* must match UCS optimal cost (300m)
    astar = AStarSearch()
    res = astar.run(syn_graph, source=1, destination=4, objective=CostObjective.DISTANCE)
    assert res.solution_found is True
    assert res.node_path == [1, 2, 3, 4]
    assert res.total_distance_meters == 300.0
    assert res.total_objective_cost == 300.0

# ============================================================================
# 3. Parallel edges with different costs
# ============================================================================
def test_case_parallel_edges_resolution(syn_graph):
    # Node 2 -> 3 has e_2_3_cheap (100m) and e_2_3_expensive (500m)
    # Cost-optimal algorithms must select e_2_3_cheap
    ucs = UniformCostSearch()
    res = ucs.run(syn_graph, source=2, destination=3)
    assert res.solution_found is True
    assert res.edge_path == ["e_2_3_cheap"]
    assert res.total_distance_meters == 100.0

# ============================================================================
# 4. Blocked edges handling
# ============================================================================
def test_case_blocked_edge_avoidance(syn_graph):
    # e_1_3_blocked connects 1 -> 3 with 50m, but is_blocked=True
    # Search must not traverse e_1_3_blocked; instead goes 1 -> 2 -> 3
    ucs = UniformCostSearch()
    res = ucs.run(syn_graph, source=1, destination=3)
    assert res.solution_found is True
    assert "e_1_3_blocked" not in res.edge_path
    assert res.node_path == [1, 2, 3]

# ============================================================================
# 5. One-way road restrictions
# ============================================================================
def test_case_oneway_restrictions(syn_graph):
    # 4 -> 5 exists via e_4_5_oneway, but 5 -> 4 does not exist
    ucs = UniformCostSearch()
    # Forward works
    res_fwd = ucs.run(syn_graph, source=4, destination=5)
    assert res_fwd.solution_found is True
    assert res_fwd.node_path == [4, 5]

    # Reverse must fail
    res_rev = ucs.run(syn_graph, source=5, destination=4)
    assert res_rev.solution_found is False
    assert res_rev.node_path == []
    assert res_rev.execution_status == "NO_PATH_FOUND"

# ============================================================================
# 6. Disconnected source and destination
# ============================================================================
def test_case_disconnected_graph(syn_graph):
    # Node 6 has no edges
    for algo in [BreadthFirstSearch(), DepthFirstSearch(), UniformCostSearch(), IterativeDeepeningSearch(), AStarSearch(), WeightedAStarSearch()]:
        res = algo.run(syn_graph, source=1, destination=6)
        assert res.solution_found is False
        assert res.node_path == []

# ============================================================================
# 7. Invalid node IDs
# ============================================================================
def test_case_invalid_node_ids(syn_graph):
    ucs = UniformCostSearch()
    res_bad_src = ucs.run(syn_graph, source=9999, destination=4)
    assert res_bad_src.solution_found is False
    assert "Source node #9999 does not exist" in res_bad_src.execution_status

    res_bad_dst = ucs.run(syn_graph, source=1, destination=9999)
    assert res_bad_dst.solution_found is False
    assert "Destination node #9999 does not exist" in res_bad_dst.execution_status

# ============================================================================
# 8. Zero-cost edge handling
# ============================================================================
def test_case_zero_cost_edge(syn_graph):
    # 1 -> 7 has zero length
    ucs = UniformCostSearch()
    res = ucs.run(syn_graph, source=1, destination=7)
    assert res.solution_found is True
    assert res.node_path == [1, 7]
    assert res.total_distance_meters == 0.0

# ============================================================================
# 9. Weighted A* consistency: w = 1.0 matches A*
# ============================================================================
def test_case_weighted_astar_matches_astar_at_w1(syn_graph):
    astar = AStarSearch()
    w_astar = WeightedAStarSearch()

    res_astar = astar.run(syn_graph, source=1, destination=4, objective=CostObjective.DISTANCE)
    res_w1 = w_astar.run(syn_graph, source=1, destination=4, objective=CostObjective.DISTANCE, weight=1.0)

    assert res_astar.solution_found is True
    assert res_w1.solution_found is True
    assert res_astar.node_path == res_w1.node_path
    assert res_astar.edge_path == res_w1.edge_path
    assert res_astar.total_objective_cost == res_w1.total_objective_cost

def test_case_weighted_astar_bounded_suboptimality(syn_graph):
    # Weighted A* with w=2.0 must return a valid path whose cost <= 2.0 * optimal_cost
    w_astar = WeightedAStarSearch()
    res_w2 = w_astar.run(syn_graph, source=1, destination=4, weight=2.0)
    assert res_w2.solution_found is True
    optimal_cost = 300.0
    assert res_w2.total_objective_cost <= 2.0 * optimal_cost

def test_case_weighted_astar_invalid_weight(syn_graph):
    w_astar = WeightedAStarSearch()
    with pytest.raises(ValueError) as exc:
        w_astar.run(syn_graph, source=1, destination=4, weight=0.5)
    assert "weight must be >= 1.0" in str(exc.value)

# ============================================================================
# 10. Iterative Deepening Search consistency
# ============================================================================
def test_case_ids_depth_consistency(syn_graph):
    ids = IterativeDeepeningSearch()
    # 1 -> 4 direct hop takes depth 1
    res_d1 = ids.run(syn_graph, source=1, destination=4, max_depth=1)
    assert res_d1.solution_found is True
    assert res_d1.node_path == [1, 4]

    # Destination 3 requires 2 hops (1 -> 2 -> 3). With max_depth=1 it must cut off
    res_cutoff = ids.run(syn_graph, source=1, destination=3, max_depth=1)
    assert res_cutoff.solution_found is False
    assert res_cutoff.execution_status == "DEPTH_LIMITED_CUTOFF"

    # With max_depth=2 it succeeds
    res_d2 = ids.run(syn_graph, source=1, destination=3, max_depth=2)
    assert res_d2.solution_found is True
    assert res_d2.node_path == [1, 2, 3]

# ============================================================================
# 11. Event Trace and Metrics Validation
# ============================================================================
def test_case_event_trace_integrity(syn_graph):
    ucs = UniformCostSearch()
    res = ucs.run(syn_graph, source=1, destination=4)
    assert len(res.events) > 0

    first_event = res.events[0]
    assert first_event.event_type.value == "START"
    assert first_event.node_id == 1

    last_event = res.events[-1]
    assert last_event.event_type.value == "GOAL_FOUND"
    assert last_event.node_id == 4

    # Verify metrics accuracy
    assert res.metrics.solution_found is True
    assert res.metrics.nodes_expanded > 0
    assert res.metrics.nodes_discovered >= res.metrics.nodes_expanded
    assert res.metrics.max_frontier_size >= 1
    assert res.metrics.execution_time_ms >= 0.0

