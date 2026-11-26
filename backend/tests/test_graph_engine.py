import pytest
from app.core.graph_engine import graph_engine
from app.core.cost_model import CostObjective
from app.models.schemas import SnapRequest
from app.api.routes_graph import (
    get_graph_engine_health,
    snap_coordinate,
    get_node_neighbors
)
from fastapi import HTTPException

@pytest.fixture(scope="module")
def engine():
    graph_engine.initialize()
    return graph_engine

def test_engine_node_and_edge_counts(engine):
    assert len(engine.nodes_dict) == 3416
    assert len(engine.edges_dict) == 6961

def test_outgoing_neighbors_semantics(engine):
    # For all nodes with outgoing edges, successors must be connected via outgoing edges only
    tested = 0
    for node_id, outgoing in engine.outgoing_adjacency.items():
        if not outgoing:
            continue
        neighbors = engine.get_neighbors(node_id, objective=CostObjective.DISTANCE)
        assert len(neighbors) == len(outgoing)
        for n in neighbors:
            assert n["cost"] >= 0
            assert n["length"] > 0
            assert "target_node_id" in n
            assert n["target_node_id"] in engine.nodes_dict
        tested += 1
        if tested > 50:
            break

def test_parallel_edges_evaluation(engine):
    count = engine.get_repeated_uv_pairs_count()
    assert count >= 0
    # Test parallel edges query for any pair
    for (u, v), edges in engine.parallel_edges_map.items():
        if len(edges) > 1:
            res = engine.get_parallel_edges(u, v)
            assert len(res) == len(edges)
            break

def test_api_graph_health():
    data = get_graph_engine_health()
    assert data.status == "operational"
    assert data.total_nodes == 3416
    assert data.total_edges == 6961
    assert data.spatial_index_ready is True
    assert data.crs == "EPSG:32646"

def test_api_snap_valid_coordinate():
    req = SnapRequest(lat=23.7461, lon=90.3742, max_distance_meters=500.0)
    data = snap_coordinate(req)
    assert data.snapped_node_id in graph_engine.nodes_dict
    assert data.snapping_distance_meters > 0
    assert data.original_lat == 23.7461
    assert data.original_lon == 90.3742

def test_api_snap_out_of_bounds():
    req = SnapRequest(lat=22.0, lon=90.0, max_distance_meters=500.0)
    with pytest.raises(HTTPException) as exc:
        snap_coordinate(req)
    assert exc.value.status_code == 404

def test_api_node_neighbors_success():
    first_node_id = list(graph_engine.nodes_dict.keys())[0]
    data = get_node_neighbors(first_node_id, objective=CostObjective.TIME)
    assert data.source_node_id == first_node_id
    assert data.total_outgoing_edges >= 0
    assert isinstance(data.outgoing_edges, list)

def test_api_node_neighbors_not_found():
    with pytest.raises(HTTPException) as exc:
        get_node_neighbors(99999999999999)
    assert exc.value.status_code == 404
