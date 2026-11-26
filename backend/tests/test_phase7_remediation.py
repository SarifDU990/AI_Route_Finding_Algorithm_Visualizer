import pytest
import math
from app.core.graph_engine import graph_engine
from app.core.cost_model import CostObjective, EdgeCostCalculator
from app.scenarios.scenario_manager import ScenarioManager
from app.algorithms.registry import get_algorithm
from app.algorithms.heuristics import HeuristicCalculator, MAX_NETWORK_SPEED_MPS, haversine_distance
from app.experiments.experiment_db import experiment_db
from app.api.routes_algorithms import compare_routes_diff
from app.api.routes_experiments import save_new_experiment, get_experiment_details
from app.models.schemas import RouteDiffRequest, SaveExperimentRequest

SOURCE_NODE = 12633560757
DEST_NODE = 4957614023

@pytest.fixture(autouse=True)
def setup_and_teardown():
    if not graph_engine.is_ready:
        graph_engine.initialize()
    manager = ScenarioManager.get_instance()
    manager.reset()
    yield
    manager.reset()

def test_heuristic_admissibility_and_consistency_distance():
    """
    Validates that Distance heuristic h_dist(n) = haversine(n, goal):
    1. Admissibility: h_dist(n) <= true shortest distance h*(n).
    2. Consistency: h_dist(u) <= c(u, v) + h_dist(v) for all outgoing edges (u, v).
    """
    goal_data = graph_engine.get_node(DEST_NODE)
    algo_ucs = get_algorithm("UCS")
    
    # 1. Test Admissibility against ground-truth shortest path cost (UCS)
    sample_nodes = [SOURCE_NODE]
    for _ in range(5):
        nbrs = graph_engine.get_neighbors(sample_nodes[-1])
        if nbrs:
            sample_nodes.append(nbrs[0]["target_node_id"])

    for node_id in sample_nodes:
        node_data = graph_engine.get_node(node_id)
        h_val = HeuristicCalculator.calculate(node_data, goal_data, CostObjective.DISTANCE)
        ucs_res = algo_ucs.run(graph_engine, node_id, DEST_NODE, CostObjective.DISTANCE)
        if ucs_res.solution_found:
            assert h_val <= ucs_res.total_distance_meters + 1e-3, (
                f"Heuristic {h_val} exceeds true distance {ucs_res.total_distance_meters}"
            )

    # 2. Test Monotonicity/Consistency across 50 real edges in graph
    examined = 0
    for u, u_data in list(graph_engine.nodes_dict.items())[:50]:
        h_u = HeuristicCalculator.calculate(u_data, goal_data, CostObjective.DISTANCE)
        for edge in graph_engine.get_neighbors(u):
            v = edge["target_node_id"]
            v_data = graph_engine.get_node(v)
            h_v = HeuristicCalculator.calculate(v_data, goal_data, CostObjective.DISTANCE)
            cost = edge["cost"]  # distance cost in meters
            # Triangle inequality: h(u) <= c(u, v) + h(v)
            assert h_u <= cost + h_v + 1e-4, f"Distance consistency violated for edge {u}->{v}"
            examined += 1
            if examined >= 100:
                break
        if examined >= 100:
            break

def test_heuristic_admissibility_and_consistency_time():
    """
    Validates that Travel Time heuristic h_time(n) = haversine(n, goal) / MAX_NETWORK_SPEED_MPS:
    1. Max network speed >= actual max speed in the graph.
    2. Admissibility: h_time(n) <= true shortest travel time h*(n).
    3. Consistency: h_time(u) <= c_time(u, v) + h_time(v) for all outgoing edges.
    """
    # 1. Verify MAX_NETWORK_SPEED_MPS is a valid upper bound
    all_speeds_mps = [(e.get("base_speed_kph", 20.0) / 3.6) for e in graph_engine.edges_dict.values()]
    max_graph_speed_mps = max(all_speeds_mps)
    assert MAX_NETWORK_SPEED_MPS >= max_graph_speed_mps, (
        f"MAX_NETWORK_SPEED_MPS ({MAX_NETWORK_SPEED_MPS}) is below max graph speed ({max_graph_speed_mps})"
    )

    goal_data = graph_engine.get_node(DEST_NODE)
    algo_ucs = get_algorithm("UCS")

    # 2. Test Admissibility against ground-truth shortest travel time
    ucs_res = algo_ucs.run(graph_engine, SOURCE_NODE, DEST_NODE, CostObjective.TIME)
    assert ucs_res.solution_found is True
    source_data = graph_engine.get_node(SOURCE_NODE)
    h_time_val = HeuristicCalculator.calculate(source_data, goal_data, CostObjective.TIME)
    assert h_time_val <= ucs_res.total_travel_time_seconds + 1e-3

    # 3. Test Consistency on 100 edges
    examined = 0
    for u, u_data in list(graph_engine.nodes_dict.items())[:50]:
        h_u = HeuristicCalculator.calculate(u_data, goal_data, CostObjective.TIME)
        for edge in graph_engine.get_neighbors(u, objective=CostObjective.TIME):
            v = edge["target_node_id"]
            v_data = graph_engine.get_node(v)
            h_v = HeuristicCalculator.calculate(v_data, goal_data, CostObjective.TIME)
            cost_time = edge["cost"]
            assert h_u <= cost_time + h_v + 1e-4, f"Travel time consistency violated for {u}->{v}"
            examined += 1
            if examined >= 100:
                break
        if examined >= 100:
            break

def test_heuristic_admissibility_and_consistency_generalized():
    """
    Validates that Generalized Cost heuristic h_gen(n) = alpha_time * h_time + beta_dist * h_dist:
    1. Admissibility: h_gen(n) <= true shortest generalized cost.
    2. Consistency: h_gen(u) <= c_gen(u, v) + h_gen(v).
    """
    goal_data = graph_engine.get_node(DEST_NODE)
    algo_ucs = get_algorithm("UCS")

    # 1. Test Admissibility
    ucs_res = algo_ucs.run(graph_engine, SOURCE_NODE, DEST_NODE, CostObjective.GENERALIZED)
    assert ucs_res.solution_found is True
    source_data = graph_engine.get_node(SOURCE_NODE)
    h_gen_val = HeuristicCalculator.calculate(source_data, goal_data, CostObjective.GENERALIZED)
    assert h_gen_val <= ucs_res.total_objective_cost + 1e-3

    # 2. Test Consistency on 100 edges
    examined = 0
    for u, u_data in list(graph_engine.nodes_dict.items())[:50]:
        h_u = HeuristicCalculator.calculate(u_data, goal_data, CostObjective.GENERALIZED)
        for edge in graph_engine.get_neighbors(u, objective=CostObjective.GENERALIZED):
            v = edge["target_node_id"]
            v_data = graph_engine.get_node(v)
            h_v = HeuristicCalculator.calculate(v_data, goal_data, CostObjective.GENERALIZED)
            cost_gen = edge["cost"]
            assert h_u <= cost_gen + h_v + 1e-4, f"Generalized cost consistency violated for {u}->{v}"
            examined += 1
            if examined >= 100:
                break
        if examined >= 100:
            break

def test_simultaneous_baseline_and_updated_route_data():
    """
    Verifies that baseline and updated route records exist simultaneously in SQLite
    without mutual corruption or metric loss.
    """
    manager = ScenarioManager.get_instance()
    manager.reset()
    algo = get_algorithm("ASTAR")

    # 1. Baseline Run
    base_res = algo.run(graph_engine, SOURCE_NODE, DEST_NODE, CostObjective.DISTANCE)
    assert base_res.solution_found is True

    base_id = save_new_experiment(SaveExperimentRequest(
        name="Baseline Pre-Closure Run",
        algorithm="ASTAR",
        source_node=SOURCE_NODE,
        destination_node=DEST_NODE,
        cost_objective="DISTANCE",
        weight=1.0,
        scenario_version=0,
        nodes_expanded=base_res.metrics.nodes_expanded,
        nodes_generated=base_res.metrics.nodes_generated,
        max_frontier_size=base_res.metrics.max_frontier_size,
        execution_time_ms=base_res.metrics.execution_time_ms,
        path_distance_m=base_res.total_distance_meters,
        path_cost=base_res.total_objective_cost,
        travel_time_s=base_res.total_travel_time_seconds,
        solution_found=True,
        hops_count=len(base_res.node_path) - 1,
        node_path=base_res.node_path,
        edge_path=base_res.edge_path,
        notes="Stored baseline for simultaneous overlay"
    )).id

    # 2. Close an edge
    target_edge = base_res.edge_path[len(base_res.edge_path) // 2]
    manager.apply_closure([target_edge], is_blocked=True)
    assert manager.version >= 1

    # 3. Replanned Run
    replan_res = algo.run(graph_engine, SOURCE_NODE, DEST_NODE, CostObjective.DISTANCE)
    assert replan_res.solution_found is True

    replan_id = save_new_experiment(SaveExperimentRequest(
        name="Replanned Detour Run",
        algorithm="ASTAR",
        source_node=SOURCE_NODE,
        destination_node=DEST_NODE,
        cost_objective="DISTANCE",
        weight=1.0,
        scenario_version=manager.version,
        nodes_expanded=replan_res.metrics.nodes_expanded,
        nodes_generated=replan_res.metrics.nodes_generated,
        max_frontier_size=replan_res.metrics.max_frontier_size,
        execution_time_ms=replan_res.metrics.execution_time_ms,
        path_distance_m=replan_res.total_distance_meters,
        path_cost=replan_res.total_objective_cost,
        travel_time_s=replan_res.total_travel_time_seconds,
        solution_found=True,
        hops_count=len(replan_res.node_path) - 1,
        node_path=replan_res.node_path,
        edge_path=replan_res.edge_path,
        notes="Stored replanned route avoiding closure"
    )).id

    # 4. Fetch both simultaneously
    exp_a = get_experiment_details(base_id)
    exp_b = get_experiment_details(replan_id)

    assert exp_a.id == base_id
    assert exp_b.id == replan_id
    assert exp_a.scenario_version == 0
    assert exp_b.scenario_version >= 1
    assert target_edge in exp_a.edge_path
    assert target_edge not in exp_b.edge_path

def test_segment_classification_shared_removed_detour():
    """
    Verifies that route diff produces an exact mathematical partition of edges:
    - baseline_edges = common U removed
    - alternative_edges = common U added_detour
    - Disjoint intersections
    """
    edges = list(graph_engine.edges_dict.keys())
    base_edges = edges[0:6]   # [e0, e1, e2, e3, e4, e5]
    alt_edges = [edges[0], edges[1]] + edges[10:14] + [edges[5]] # [e0, e1, e10, e11, e12, e13, e5]

    diff = compare_routes_diff(RouteDiffRequest(
        baseline_edge_path=base_edges,
        alternative_edge_path=alt_edges
    ))

    common_set = set(diff.common_edge_ids)
    removed_set = set(diff.removed_edge_ids)
    added_set = set(diff.added_detour_edge_ids)
    base_set = set(base_edges)
    alt_set = set(alt_edges)

    # 1. Exact partition of baseline
    assert common_set.union(removed_set) == base_set
    assert common_set.intersection(removed_set) == set()

    # 2. Exact partition of alternative
    assert common_set.union(added_set) == alt_set
    assert common_set.intersection(added_set) == set()

    # 3. Removed and added are disjoint
    assert removed_set.intersection(added_set) == set()

    # 4. Metric counts match
    assert diff.total_common_edges == 3 # e0, e1, e5
    assert diff.total_removed_edges == 3 # e2, e3, e4
    assert diff.total_added_detour_edges == 4 # e10, e11, e12, e13

def test_no_route_comparison_behavior():
    """
    Verifies that when a replanned search fails (no route possible),
    the comparison handles empty paths gracefully without division errors.
    """
    edges = list(graph_engine.edges_dict.keys())
    base_edges = edges[0:5]

    diff = compare_routes_diff(RouteDiffRequest(
        baseline_edge_path=base_edges,
        alternative_edge_path=[]
    ))

    assert diff.total_common_edges == 0
    assert diff.total_removed_edges == 5
    assert diff.total_added_detour_edges == 0
    assert diff.delta_distance_m == -diff.baseline_distance_m
    assert len(diff.detour_explanation) > 0

def test_scenario_version_consistency_of_both_overlays():
    """
    Verifies that baseline overlay preserves version 0 while replanned overlay records version 1,
    and that subsequent scenario resets or changes do not mutate the stored records.
    """
    manager = ScenarioManager.get_instance()
    manager.reset()
    initial_ver = manager.version

    rec1 = save_new_experiment(SaveExperimentRequest(
        name="Version 0 Snapshot",
        algorithm="UCS",
        source_node=SOURCE_NODE,
        destination_node=DEST_NODE,
        cost_objective="DISTANCE",
        scenario_version=initial_ver,
        nodes_expanded=100,
        nodes_generated=200,
        max_frontier_size=30,
        execution_time_ms=10.0,
        path_distance_m=1500.0,
        path_cost=1500.0,
        travel_time_s=180.0,
        solution_found=True,
        hops_count=10,
        node_path=[1, 2, 3],
        edge_path=["e1", "e2"]
    ))

    # Advance version twice
    manager.apply_closure([list(graph_engine.edges_dict.keys())[0]], is_blocked=True)
    manager.apply_closure([list(graph_engine.edges_dict.keys())[1]], is_blocked=True)
    assert manager.version == initial_ver + 2

    rec2 = save_new_experiment(SaveExperimentRequest(
        name="Version 2 Snapshot",
        algorithm="UCS",
        source_node=SOURCE_NODE,
        destination_node=DEST_NODE,
        cost_objective="DISTANCE",
        scenario_version=manager.version,
        nodes_expanded=120,
        nodes_generated=240,
        max_frontier_size=35,
        execution_time_ms=12.0,
        path_distance_m=1600.0,
        path_cost=1600.0,
        travel_time_s=195.0,
        solution_found=True,
        hops_count=11,
        node_path=[1, 4, 3],
        edge_path=["e3", "e4"]
    ))

    # Reset manager
    manager.reset()

    # Re-fetch from DB
    exp1 = get_experiment_details(rec1.id)
    exp2 = get_experiment_details(rec2.id)

    assert exp1.scenario_version == initial_ver
    assert exp2.scenario_version == initial_ver + 2

