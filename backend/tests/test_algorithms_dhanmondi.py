import pytest
from app.core.graph_engine import graph_engine
from app.core.cost_model import CostObjective
from app.algorithms import (
    BreadthFirstSearch,
    DepthFirstSearch,
    UniformCostSearch,
    IterativeDeepeningSearch,
    AStarSearch,
    WeightedAStarSearch
)
from app.api.routes_algorithms import (
    get_algorithms_list,
    run_search_algorithm
)
from app.models.schemas import AlgorithmRunRequest
from fastapi import HTTPException

# Test nodes from Dhanmondi road network (Dhanmondi Lake / Mirpur Rd area)
SOURCE_NODE = 12633560757
DEST_NODE = 4957614023

@pytest.fixture(scope="module")
def engine():
    if not graph_engine.is_ready:
        graph_engine.initialize()
    return graph_engine

def test_api_algorithms_list():
    algos = get_algorithms_list()
    assert len(algos) == 6
    ids = [a["id"] for a in algos]
    assert "BFS" in ids
    assert "DFS" in ids
    assert "UCS" in ids
    assert "IDS" in ids
    assert "ASTAR" in ids
    assert "WEIGHTED_ASTAR" in ids

def test_dhanmondi_bfs(engine):
    bfs = BreadthFirstSearch()
    res = bfs.run(engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.DISTANCE)
    assert res.solution_found is True
    assert len(res.node_path) >= 2
    assert res.node_path[0] == SOURCE_NODE
    assert res.node_path[-1] == DEST_NODE
    assert len(res.edge_path) == len(res.node_path) - 1
    assert res.total_distance_meters > 0
    assert len(res.events) > 0
    assert res.metrics.nodes_expanded > 0

def test_dhanmondi_dfs(engine):
    dfs = DepthFirstSearch()
    res = dfs.run(engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.DISTANCE)
    assert res.solution_found is True
    assert len(res.node_path) >= 2
    assert res.node_path[0] == SOURCE_NODE
    assert res.node_path[-1] == DEST_NODE
    assert len(res.edge_path) == len(res.node_path) - 1
    assert res.total_distance_meters > 0

def test_dhanmondi_ucs_distance(engine):
    ucs = UniformCostSearch()
    res = ucs.run(engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.DISTANCE)
    assert res.solution_found is True
    assert len(res.node_path) >= 2
    assert res.node_path[0] == SOURCE_NODE
    assert res.node_path[-1] == DEST_NODE
    assert res.total_distance_meters > 0
    assert res.total_objective_cost == res.total_distance_meters

def test_dhanmondi_ucs_time(engine):
    ucs = UniformCostSearch()
    res = ucs.run(engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.TIME)
    assert res.solution_found is True
    assert len(res.node_path) >= 2
    assert res.total_travel_time_seconds > 0
    assert res.total_objective_cost == res.total_travel_time_seconds

def test_dhanmondi_astar_matches_ucs_optimal_distance(engine):
    ucs = UniformCostSearch()
    astar = AStarSearch()

    res_ucs = ucs.run(engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.DISTANCE)
    res_astar = astar.run(engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.DISTANCE)

    assert res_ucs.solution_found is True
    assert res_astar.solution_found is True
    # Due to admissible Haversine heuristic, A* must find the exact same optimal cost as UCS
    assert abs(res_astar.total_objective_cost - res_ucs.total_objective_cost) < 1e-2
    # A* should expand fewer or equal states compared to UCS
    assert res_astar.metrics.nodes_expanded <= res_ucs.metrics.nodes_expanded

def test_dhanmondi_astar_matches_ucs_optimal_time(engine):
    ucs = UniformCostSearch()
    astar = AStarSearch()

    res_ucs = ucs.run(engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.TIME)
    res_astar = astar.run(engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.TIME)

    assert res_ucs.solution_found is True
    assert res_astar.solution_found is True
    # Exact optimal travel time match
    assert abs(res_astar.total_objective_cost - res_ucs.total_objective_cost) < 1e-2
    assert res_astar.metrics.nodes_expanded <= res_ucs.metrics.nodes_expanded

def test_dhanmondi_weighted_astar_w1_matches_astar(engine):
    astar = AStarSearch()
    w_astar = WeightedAStarSearch()

    res_astar = astar.run(engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.DISTANCE)
    res_w1 = w_astar.run(engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.DISTANCE, weight=1.0)

    assert res_astar.solution_found is True
    assert res_w1.solution_found is True
    assert abs(res_w1.total_objective_cost - res_astar.total_objective_cost) < 1e-2

def test_dhanmondi_weighted_astar_higher_weights(engine):
    astar = AStarSearch()
    w_astar = WeightedAStarSearch()

    res_astar = astar.run(engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.DISTANCE)
    res_w2 = w_astar.run(engine, source=SOURCE_NODE, destination=DEST_NODE, objective=CostObjective.DISTANCE, weight=2.0)

    assert res_w2.solution_found is True
    # Suboptimality bound check: cost <= 2.0 * C*
    assert res_w2.total_objective_cost <= 2.0 * res_astar.total_objective_cost

def test_dhanmondi_ids(engine):
    # Test IDS on small neighborhood distance (e.g. 5 hops)
    ids = IterativeDeepeningSearch()
    # Direct neighbor of SOURCE_NODE
    neighbors = engine.get_neighbors(SOURCE_NODE)
    target = neighbors[0]["target_node_id"]

    res = ids.run(engine, source=SOURCE_NODE, destination=target, max_depth=5)
    assert res.solution_found is True
    assert res.node_path[0] == SOURCE_NODE
    assert res.node_path[-1] == target

def test_api_run_search_endpoint():
    req = AlgorithmRunRequest(
        source_node_id=SOURCE_NODE,
        destination_node_id=DEST_NODE,
        algorithm="ASTAR",
        cost_objective=CostObjective.DISTANCE
    )
    res = run_search_algorithm(req)
    assert res.solution_found is True
    assert res.algorithm == "A* Search"
    assert len(res.node_path) >= 2
    assert len(res.events) > 0
    assert res.metrics.nodes_expanded > 0

def test_api_run_invalid_algorithm():
    req = AlgorithmRunRequest(
        source_node_id=SOURCE_NODE,
        destination_node_id=DEST_NODE,
        algorithm="NON_EXISTENT_ALGO"
    )
    with pytest.raises(HTTPException) as exc:
        run_search_algorithm(req)
    assert exc.value.status_code == 400

