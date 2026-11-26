import pytest

from app.core.graph_engine import graph_engine
from app.core.cost_model import CostObjective
from app.experiments.experiment_db import experiment_db
from app.api.routes_algorithms import (
    compare_algorithms,
    run_tournament,
    run_heuristic_lab,
    compare_routes_diff
)
from app.api.routes_experiments import (
    list_saved_experiments,
    save_new_experiment,
    get_experiment_details,
    delete_single_experiment,
    clear_all_experiments,
    export_experiments_to_csv,
    compare_two_experiments
)
from app.models.schemas import (
    AlgorithmComparisonRequest,
    AlgorithmTournamentRequest,
    HeuristicLabRequest,
    RouteDiffRequest,
    SaveExperimentRequest,
    ExperimentCompareRequest
)

SOURCE_NODE = 12633560757
DEST_NODE = 4957614023

@pytest.fixture(scope="module", autouse=True)
def ensure_engine_initialized():
    if not graph_engine.is_ready:
        graph_engine.initialize()

def test_api_algorithms_compare():
    req = AlgorithmComparisonRequest(
        source_node_id=SOURCE_NODE,
        destination_node_id=DEST_NODE,
        cost_objective=CostObjective.DISTANCE,
        algorithms=["BFS", "DFS", "UCS", "ASTAR", "WEIGHTED_ASTAR"]
    )
    res = compare_algorithms(req)

    assert res.source == SOURCE_NODE
    assert res.destination == DEST_NODE
    assert res.cost_objective.upper() == "DISTANCE"
    assert len(res.results) == 5
    assert res.best_cost_algorithm in ["UCS", "ASTAR", "WEIGHTED_ASTAR", "BFS"]
    assert res.fastest_algorithm is not None
    assert res.fewest_expanded_nodes_algorithm is not None

def test_api_algorithms_tournament():
    req = AlgorithmTournamentRequest(
        source_node_id=SOURCE_NODE,
        destination_node_id=DEST_NODE,
        cost_objective=CostObjective.DISTANCE,
        criterion="cost"
    )
    res = run_tournament(req)

    assert res.criterion == "cost"
    assert res.winner.medal == "GOLD"
    assert res.winner.rank == 1
    assert res.winner.differential_pct == 0.0
    assert len(res.leaderboard) >= 5
    assert len(res.academic_summary) > 0

def test_api_heuristic_lab_bounded_suboptimality():
    req = HeuristicLabRequest(
        source_node_id=SOURCE_NODE,
        destination_node_id=DEST_NODE,
        cost_objective=CostObjective.DISTANCE,
        weights=[1.0, 1.5, 2.0, 3.0]
    )
    res = run_heuristic_lab(req)

    assert len(res.data_points) == 4
    opt_cost = res.optimal_cost

    for pt in res.data_points:
        w = pt.weight
        cost = pt.path_cost
        # Mathematical bound: Cost <= w * Cost*
        assert cost <= (w * opt_cost) + 1.0

def test_api_route_diff():
    edges = list(graph_engine.edges_dict.keys())
    base_path = edges[:5]
    alt_path = [edges[0]] + edges[6:9] + [edges[4]]

    req = RouteDiffRequest(
        baseline_edge_path=base_path,
        alternative_edge_path=alt_path
    )
    res = compare_routes_diff(req)

    assert res.total_common_edges == 2
    assert res.total_added_detour_edges == 3
    assert res.total_removed_edges == 3
    assert len(res.detour_explanation) > 0

def test_experiment_crud_and_csv_export():
    experiment_db.clear_all()

    # 1. Save two experiment runs
    exp1_req = SaveExperimentRequest(
        name="UCS Baseline Run",
        algorithm="UCS",
        source_node=1001,
        destination_node=1050,
        cost_objective="DISTANCE",
        weight=1.0,
        scenario_version=0,
        nodes_expanded=145,
        nodes_generated=290,
        max_frontier_size=42,
        execution_time_ms=12.5,
        path_distance_m=1250.0,
        path_cost=1250.0,
        travel_time_s=150.0,
        solution_found=True,
        hops_count=8,
        node_path=[1001, 1010, 1020, 1050],
        edge_path=["e1", "e2", "e3"]
    )
    exp2_req = SaveExperimentRequest(
        name="A* Informed Run",
        algorithm="ASTAR",
        source_node=1001,
        destination_node=1050,
        cost_objective="DISTANCE",
        weight=1.0,
        scenario_version=0,
        nodes_expanded=48,
        nodes_generated=96,
        max_frontier_size=18,
        execution_time_ms=5.2,
        path_distance_m=1250.0,
        path_cost=1250.0,
        travel_time_s=150.0,
        solution_found=True,
        hops_count=8,
        node_path=[1001, 1010, 1020, 1050],
        edge_path=["e1", "e2", "e3"]
    )

    rec1 = save_new_experiment(exp1_req)
    assert rec1.id > 0
    id1 = rec1.id

    rec2 = save_new_experiment(exp2_req)
    assert rec2.id > 0
    id2 = rec2.id

    # 2. List experiments
    items = list_saved_experiments()
    assert len(items) == 2

    # 3. Get single detail
    item1 = get_experiment_details(id1)
    assert item1.algorithm == "UCS"

    # 4. Compare experiments
    comp_res = compare_two_experiments(ExperimentCompareRequest(
        experiment_id_a=id1,
        experiment_id_b=id2
    ))
    assert comp_res.delta_nodes_expanded == 48 - 145 # -97
    assert "more search-efficient" in comp_res.summary_verdict

    # 5. Export CSV
    csv_resp = export_experiments_to_csv()
    csv_text = csv_resp.body.decode("utf-8")
    assert "UCS" in csv_text
    assert "ASTAR" in csv_text

    # 6. Delete single
    del_res = delete_single_experiment(id1)
    assert del_res["status"] == "success"

    # 7. Clear all
    clear_res = clear_all_experiments()
    assert clear_res["status"] == "success"
    assert len(list_saved_experiments()) == 0
