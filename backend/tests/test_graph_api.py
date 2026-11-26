import pytest
from app.api.routes_graph import (
    get_graph_metadata,
    get_nodes,
    get_edges,
    get_geojson,
    get_single_node,
    get_single_edge
)
from fastapi import HTTPException

def test_api_graph_metadata():
    data = get_graph_metadata()
    assert data["study_area"] == "Dhanmondi"
    assert data["city"] == "Dhaka"
    assert data["country"] == "Bangladesh"
    stats = data["statistics"]
    assert stats["total_nodes"] > 1000
    assert stats["total_directed_edges"] > 2000
    assert stats["parallel_edges_count"] >= 0
    assert stats["weakly_connected_components"] >= 1
    assert stats["strongly_connected_components"] >= 1
    assert stats["total_road_length_km"] > 50

def test_api_graph_nodes_pagination():
    data = get_nodes(limit=10, offset=0)
    assert data.total > 1000
    assert len(data.nodes) == 10
    first_node = data.nodes[0]
    assert first_node.id > 0
    assert first_node.lat > 0
    assert first_node.lon > 0
    assert first_node.street_count >= 0

def test_api_graph_edges_pagination():
    data = get_edges(limit=10, offset=0)
    assert data.total > 2000
    assert len(data.edges) == 10
    first_edge = data.edges[0]
    assert first_edge.id is not None
    assert first_edge.u > 0
    assert first_edge.v > 0
    assert first_edge.length > 0
    assert first_edge.base_speed_kph > 0
    assert first_edge.base_travel_time > 0

def test_api_graph_geojson():
    data = get_geojson()
    assert data["type"] == "FeatureCollection"
    assert len(data["features"]) > 2000
    feat = data["features"][0]
    assert feat["type"] == "Feature"
    assert feat["geometry"]["type"] == "LineString"
    assert len(feat["geometry"]["coordinates"]) >= 2
    assert "properties" in feat
    assert "name" in feat["properties"]
    assert "road_type" in feat["properties"]

def test_api_single_node_and_edge():
    # Get first node
    nodes_res = get_nodes(limit=1, offset=0)
    node_id = nodes_res.nodes[0].id
    single_node = get_single_node(node_id)
    assert single_node["id"] == node_id

    # Get first edge
    edges_res = get_edges(limit=1, offset=0)
    edge_id = edges_res.edges[0].id
    single_edge = get_single_edge(edge_id)
    assert single_edge["id"] == edge_id

def test_api_node_not_found():
    with pytest.raises(HTTPException) as exc:
        get_single_node(9999999999999)
    assert exc.value.status_code == 404
