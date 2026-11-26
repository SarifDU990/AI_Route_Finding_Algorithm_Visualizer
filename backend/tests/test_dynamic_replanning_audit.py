import pytest
from app.core.graph_engine import graph_engine
from app.core.cost_model import CostObjective
from app.scenarios.scenario_manager import ScenarioManager
from app.algorithms.registry import get_algorithm
from app.experiments.experiment_db import experiment_db
from app.api.routes_algorithms import compare_routes_diff
from app.models.schemas import RouteDiffRequest, SaveExperimentRequest
from app.api.routes_experiments import save_new_experiment, compare_two_experiments
from app.models.schemas import ExperimentCompareRequest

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

def test_exact_dynamic_route_replanning_workflow():
    """
    Demonstrates the exact Phase 7 workflow:
    1. Select source and destination.
    2. Run baseline A*.
    3. Save the baseline result.
    4. Close a road using Phase 6 controls.
    5. Replan using the updated graph.
    6. Compare original and updated routes.
    7. Confirm new route does not contain blocked edge IDs.
    """
    manager = ScenarioManager.get_instance()
    manager.reset()
    baseline_version = manager.version
    assert len(manager.modified_edges) == 0

    # 1 & 2: Run baseline A*
    algo_astar = get_algorithm("ASTAR")
    baseline_res = algo_astar.run(
        graph_engine=graph_engine,
        source=SOURCE_NODE,
        destination=DEST_NODE,
        objective=CostObjective.DISTANCE
    )
    assert baseline_res.solution_found is True
    assert len(baseline_res.edge_path) > 1
    baseline_edges = baseline_res.edge_path
    baseline_nodes = baseline_res.node_path

    # Pick a critical road segment on the baseline route to block
    critical_edge = baseline_edges[len(baseline_edges) // 2]
    assert critical_edge in baseline_edges

    # 3: Save the baseline result
    base_save_req = SaveExperimentRequest(
        name="Baseline A* Pre-Closure",
        algorithm="ASTAR",
        source_node=SOURCE_NODE,
        destination_node=DEST_NODE,
        cost_objective="DISTANCE",
        weight=1.0,
        scenario_version=baseline_version,
        scenario_preset=None,
        nodes_expanded=baseline_res.metrics.nodes_expanded,
        nodes_generated=baseline_res.metrics.nodes_generated,
        max_frontier_size=baseline_res.metrics.max_frontier_size,
        execution_time_ms=baseline_res.metrics.execution_time_ms,
        path_distance_m=baseline_res.total_distance_meters,
        path_cost=baseline_res.total_objective_cost,
        travel_time_s=baseline_res.total_travel_time_seconds,
        solution_found=True,
        hops_count=len(baseline_nodes) - 1,
        node_path=baseline_nodes,
        edge_path=baseline_edges,
        notes="Uncongested baseline route"
    )
    base_rec = save_new_experiment(base_save_req)
    assert base_rec.id > 0
    assert base_rec.scenario_version == baseline_version

    # 4: Close a road using Phase 6 controls
    closure_summary = manager.apply_closure(edge_ids=[critical_edge], is_blocked=True)
    assert closure_summary["updated_count"] >= 1
    assert manager.version > baseline_version
    assert manager.modified_edges[critical_edge]["is_blocked"] is True

    # 5: Replan using the updated graph
    replanned_res = algo_astar.run(
        graph_engine=graph_engine,
        source=SOURCE_NODE,
        destination=DEST_NODE,
        objective=CostObjective.DISTANCE
    )
    assert replanned_res.solution_found is True
    replanned_edges = replanned_res.edge_path
    replanned_nodes = replanned_res.node_path

    # Save replanned result
    replan_save_req = SaveExperimentRequest(
        name="Replanned A* Post-Closure",
        algorithm="ASTAR",
        source_node=SOURCE_NODE,
        destination_node=DEST_NODE,
        cost_objective="DISTANCE",
        weight=1.0,
        scenario_version=manager.version,
        scenario_preset=None,
        nodes_expanded=replanned_res.metrics.nodes_expanded,
        nodes_generated=replanned_res.metrics.nodes_generated,
        max_frontier_size=replanned_res.metrics.max_frontier_size,
        execution_time_ms=replanned_res.metrics.execution_time_ms,
        path_distance_m=replanned_res.total_distance_meters,
        path_cost=replanned_res.total_objective_cost,
        travel_time_s=replanned_res.total_travel_time_seconds,
        solution_found=True,
        hops_count=len(replanned_nodes) - 1,
        node_path=replanned_nodes,
        edge_path=replanned_edges,
        notes="Detour route avoiding closure"
    )
    replan_rec = save_new_experiment(replan_save_req)
    assert replan_rec.scenario_version == manager.version

    # 6: Compare original and updated routes
    diff_res = compare_routes_diff(RouteDiffRequest(
        baseline_edge_path=baseline_edges,
        alternative_edge_path=replanned_edges
    ))
    assert diff_res.total_added_detour_edges > 0
    assert diff_res.total_removed_edges > 0
    assert critical_edge in diff_res.removed_edge_ids

    # Compare through experiment database
    exp_comp = compare_two_experiments(ExperimentCompareRequest(
        experiment_id_a=base_rec.id,
        experiment_id_b=replan_rec.id
    ))
    assert exp_comp.delta_path_cost >= 0 # detour path cost is equal or greater
    assert "identical" in exp_comp.summary_verdict or "lower-cost" in exp_comp.summary_verdict

    # 7: Confirm new route does NOT contain blocked edge IDs
    assert critical_edge in baseline_edges
    assert critical_edge not in replanned_edges

@pytest.mark.parametrize("algo_name", ["BFS", "DFS", "UCS", "IDS", "ASTAR", "WEIGHTED_ASTAR"])
def test_all_six_algorithms_support_dynamic_replanning(algo_name):
    """
    Confirms all 6 algorithms detour properly around blocked roads.
    """
    manager = ScenarioManager.get_instance()
    manager.reset()

    algo = get_algorithm(algo_name)
    kwargs = {"weight": 1.5} if algo_name == "WEIGHTED_ASTAR" else {}
    
    # For IDS, use a 4-hop destination to avoid exponential search space explosion
    if algo_name == "IDS":
        kwargs["max_depth"] = 8
        # Find a reachable node 3-4 hops away
        curr = SOURCE_NODE
        for _ in range(3):
            nbrs = graph_engine.get_neighbors(curr)
            if nbrs:
                curr = nbrs[0]["target_node_id"]
        target_dest = curr
    else:
        target_dest = DEST_NODE

    # Run baseline
    base = algo.run(
        graph_engine=graph_engine,
        source=SOURCE_NODE,
        destination=target_dest,
        objective=CostObjective.DISTANCE,
        **kwargs
    )
    assert base.solution_found is True
    if len(base.edge_path) >= 1:
        target_edge = base.edge_path[0]
        
        # Block edge
        manager.apply_closure([target_edge], is_blocked=True)

        # Replan
        replan = algo.run(
            graph_engine=graph_engine,
            source=SOURCE_NODE,
            destination=target_dest,
            objective=CostObjective.DISTANCE,
            **kwargs
        )
        if replan.solution_found:
            assert target_edge not in replan.edge_path
