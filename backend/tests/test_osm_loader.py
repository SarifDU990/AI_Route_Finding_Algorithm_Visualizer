import pytest
import networkx as nx
from app.network.osm_loader import OSMNetworkLoader, DHANMONDI_BBOX

@pytest.fixture(scope="module")
def graph_and_metadata():
    loader = OSMNetworkLoader(area_name="dhanmondi")
    G, metadata = loader.extract_and_process()
    return G, metadata

def test_graph_properties(graph_and_metadata):
    G, metadata = graph_and_metadata
    # Directed graph verification
    assert isinstance(G, nx.MultiDiGraph)
    assert G.is_directed() is True
    # Substantial real-world network size
    assert len(G.nodes) > 1000
    assert len(G.edges) > 2000

def test_node_coordinates_validity(graph_and_metadata):
    G, metadata = graph_and_metadata
    bbox = DHANMONDI_BBOX
    # Check that all nodes have valid coordinates within the study area
    for n, data in G.nodes(data=True):
        lat = data.get("y", data.get("lat"))
        lon = data.get("x", data.get("lon"))
        assert lat is not None and not (lat != lat)  # not NaN
        assert lon is not None and not (lon != lon)  # not NaN
        # Check geographic proximity to Dhanmondi (roughly within 23.70 to 23.80 N, 90.30 to 90.45 E)
        assert 23.70 <= lat <= 23.80, f"Node {n} latitude {lat} outside Dhaka region"
        assert 90.30 <= lon <= 90.45, f"Node {n} longitude {lon} outside Dhaka region"

def test_edge_attributes_and_lengths(graph_and_metadata):
    G, metadata = graph_and_metadata
    for u, v, k, data in G.edges(keys=True, data=True):
        length = data.get("length")
        assert length is not None
        assert length > 0, f"Edge {u}->{v} has invalid length {length}"
        assert not (length != length)  # not NaN

def test_oneway_restrictions_present(graph_and_metadata):
    G, metadata = graph_and_metadata
    oneway_flags = [bool(data.get("oneway", False)) for _, _, _, data in G.edges(keys=True, data=True)]
    # Both one-way and two-way roads exist in Dhanmondi
    assert any(oneway_flags), "No one-way road restrictions found"
    assert not all(oneway_flags), "All roads marked one-way, expected mixed topology"

def test_parallel_edges_preserved(graph_and_metadata):
    G, metadata = graph_and_metadata
    stats = metadata["statistics"]
    # Verify graph is a MultiDiGraph capable of preserving parallel edges between same intersections
    assert G.is_multigraph() is True
    assert "parallel_edges_count" in stats
    assert stats["parallel_edges_count"] >= 0

def test_connectivity_metrics(graph_and_metadata):
    G, metadata = graph_and_metadata
    stats = metadata["statistics"]
    # Verify component counts
    assert stats["weakly_connected_components"] >= 1
    assert stats["strongly_connected_components"] >= 1
    assert stats["largest_scc_nodes"] > 500, "Largest strongly connected component should cover major grid"
    assert stats["total_road_length_km"] > 50.0, "Total network road length should exceed 50km"
