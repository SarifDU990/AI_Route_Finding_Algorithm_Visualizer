"""
backend/tests/test_phase8_benchmarks.py
Automated Academic Benchmarks and Theoretical Invariants Test Suite for Phase 8.
Verifies reproducibility, optimality, bounded suboptimality, and scenario consistency.
"""

import pytest
import math
from app.core.graph_engine import graph_engine
from app.core.cost_model import CostObjective
from app.scenarios.scenario_manager import ScenarioManager
from app.algorithms import (
    BreadthFirstSearch,
    DepthFirstSearch,
    UniformCostSearch,
    IterativeDeepeningSearch,
    AStarSearch,
    WeightedAStarSearch
)

SOURCE = 12633560757  # Satmasjid Road
DEST = 4957614023     # Dhanmondi Lake / Rd 8A

@pytest.fixture(autouse=True)
def init_engine():
    if not graph_engine.is_ready:
        graph_engine.initialize()
    manager = ScenarioManager.get_instance()
    manager.reset()
    yield
    manager.reset()

def test_benchmark_ucs_and_astar_exact_optimality():
    """
    Theoretical Invariant 1:
    A* with an admissible and consistent heuristic MUST produce a path with
    the exact same optimal cost as Uniform Cost Search (UCS) for all objectives.
    """
    ucs = UniformCostSearch()
    astar = AStarSearch()

    for obj in [CostObjective.DISTANCE, CostObjective.TIME, CostObjective.GENERALIZED]:
        res_ucs = ucs.run(graph_engine, SOURCE, DEST, objective=obj)
        res_astar = astar.run(graph_engine, SOURCE, DEST, objective=obj)

        assert res_ucs.solution_found is True
        assert res_astar.solution_found is True
        # Costs must be strictly equal within floating point tolerance
        assert math.isclose(res_ucs.total_objective_cost, res_astar.total_objective_cost, abs_tol=1e-2), \
            f"UCS cost ({res_ucs.total_objective_cost}) != A* cost ({res_astar.total_objective_cost}) on {obj.value}"
        # A* must expand fewer or equal states compared to UCS
        assert res_astar.metrics.nodes_expanded <= res_ucs.metrics.nodes_expanded, \
            f"A* expanded ({res_astar.metrics.nodes_expanded}) > UCS ({res_ucs.metrics.nodes_expanded}) on {obj.value}"

def test_benchmark_weighted_astar_bounded_suboptimality():
    """
    Theoretical Invariant 2:
    Weighted A* with weight w >= 1.0 must produce a solution cost C <= w * C*,
    where C* is the optimal cost obtained by standard A* (w = 1.0).
    """
    astar = AStarSearch()
    w_astar_15 = WeightedAStarSearch()
    w_astar_20 = WeightedAStarSearch()

    res_opt = astar.run(graph_engine, SOURCE, DEST, objective=CostObjective.DISTANCE)
    opt_cost = res_opt.total_objective_cost

    res_15 = w_astar_15.run(graph_engine, SOURCE, DEST, objective=CostObjective.DISTANCE, weight=1.5)
    res_20 = w_astar_20.run(graph_engine, SOURCE, DEST, objective=CostObjective.DISTANCE, weight=2.0)

    assert res_15.solution_found is True
    assert res_20.solution_found is True

    # Check bounded suboptimality: C <= w * C*
    assert res_15.total_objective_cost <= 1.5 * opt_cost + 1e-4, \
        f"Weighted A* (w=1.5) cost ({res_15.total_objective_cost}) violated bound ({1.5 * opt_cost})"
    assert res_20.total_objective_cost <= 2.0 * opt_cost + 1e-4, \
        f"Weighted A* (w=2.0) cost ({res_20.total_objective_cost}) violated bound ({2.0 * opt_cost})"

    # Check that heuristic weighting reduces or equals node expansion effort
    assert res_15.metrics.nodes_expanded <= res_opt.metrics.nodes_expanded
    assert res_20.metrics.nodes_expanded <= res_15.metrics.nodes_expanded

def test_benchmark_bfs_and_ids_hop_optimality():
    """
    Theoretical Invariant 3:
    BFS guarantees the minimum number of edge hops.
    IDS with sufficient depth limit must find a solution with the exact same minimum hop count.
    """
    bfs = BreadthFirstSearch()
    ids = IterativeDeepeningSearch()

    res_bfs = bfs.run(graph_engine, SOURCE, DEST, objective=CostObjective.DISTANCE)
    res_ids = ids.run(graph_engine, SOURCE, DEST, objective=CostObjective.DISTANCE, max_depth=35)

    assert res_bfs.solution_found is True
    assert res_ids.solution_found is True

    hops_bfs = len(res_bfs.node_path) - 1
    hops_ids = len(res_ids.node_path) - 1

    assert hops_bfs == hops_ids, f"BFS hops ({hops_bfs}) != IDS hops ({hops_ids})"
    assert math.isclose(res_bfs.total_objective_cost, res_ids.total_objective_cost, abs_tol=1e-2)

def test_benchmark_dfs_completeness_and_suboptimality():
    """
    Theoretical Invariant 4:
    DFS is complete on finite cyclic graphs when visited states are tracked,
    but does not guarantee cost optimality or hop optimality.
    """
    dfs = DepthFirstSearch()
    astar = AStarSearch()

    res_dfs = dfs.run(graph_engine, SOURCE, DEST, objective=CostObjective.DISTANCE)
    res_astar = astar.run(graph_engine, SOURCE, DEST, objective=CostObjective.DISTANCE)

    assert res_dfs.solution_found is True
    assert res_dfs.metrics.completeness_status == "COMPLETE"
    assert res_dfs.metrics.optimality_guarantee == "NOT_GUARANTEED"
    # DFS cost is significantly higher than optimal A* on Dhanmondi
    assert res_dfs.total_objective_cost >= res_astar.total_objective_cost

def test_benchmark_scenario_snapshot_isolation():
    """
    Theoretical Invariant 5:
    Environmental updates bump scenario version.
    Baseline runs and replanned runs must strictly maintain their distinct version stamps.
    """
    manager = ScenarioManager.get_instance()
    manager.reset()
    baseline_version = manager.version
    assert len(manager.modified_edges) == 0

    astar = AStarSearch()
    base_res = astar.run(graph_engine, SOURCE, DEST, objective=CostObjective.DISTANCE)
    base_cost = base_res.total_objective_cost
    critical_edge = base_res.edge_path[len(base_res.edge_path) // 2]

    # Apply road closure
    manager.apply_closure([critical_edge], is_blocked=True, both_directions=True)
    assert manager.version > baseline_version
    updated_version = manager.version

    # Replan
    replanned_res = astar.run(graph_engine, SOURCE, DEST, objective=CostObjective.DISTANCE)
    assert replanned_res.solution_found is True
    assert critical_edge not in replanned_res.edge_path
    # Cost should strictly increase because shortest path was blocked
    assert replanned_res.total_objective_cost > base_cost

    # Scenario restore
    manager.restore_version(baseline_version)
    assert manager.version > updated_version  # History preserves revision
    assert critical_edge not in manager.modified_edges

    restored_res = astar.run(graph_engine, SOURCE, DEST, objective=CostObjective.DISTANCE)
    assert math.isclose(restored_res.total_objective_cost, base_cost, abs_tol=1e-2)
