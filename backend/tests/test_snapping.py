import pytest
import math
from app.network.spatial_indexer import (
    SpatialNodeIndexer,
    InvalidCoordinatesError,
    SnappingOutOfBoundsError
)
from app.core.graph_engine import graph_engine

@pytest.fixture(scope="module")
def initialized_engine():
    graph_engine.initialize()
    return graph_engine

def test_snapping_exact_node_location(initialized_engine):
    # Snap to the exact coordinates of an existing node in Dhanmondi
    sample_node = list(initialized_engine.nodes_dict.values())[0]
    result = initialized_engine.snap_coordinate(
        lat=sample_node["lat"],
        lon=sample_node["lon"],
        max_distance_meters=100.0
    )
    assert result["snapped_node_id"] == sample_node["id"]
    assert result["snapping_distance_meters"] < 0.05
    assert result["original_lat"] == sample_node["lat"]
    assert result["original_lon"] == sample_node["lon"]

def test_snapping_dhanmondi_center(initialized_engine):
    # Center of Dhanmondi (23.7461, 90.3742)
    result = initialized_engine.snap_coordinate(
        lat=23.7461,
        lon=90.3742,
        max_distance_meters=500.0
    )
    assert "snapped_node_id" in result
    assert result["snapped_node_id"] in initialized_engine.nodes_dict
    assert result["snapping_distance_meters"] > 0
    assert result["snapping_distance_meters"] < 300.0  # Dense Dhanmondi grid has an intersection within 300m
    assert result["haversine_distance_meters"] > 0

def test_snapping_out_of_bounds_raises_error(initialized_engine):
    # Location far outside Dhanmondi (e.g. Chittagong: lat 22.35, lon 91.78)
    with pytest.raises(SnappingOutOfBoundsError):
        initialized_engine.snap_coordinate(
            lat=22.3568,
            lon=91.7832,
            max_distance_meters=500.0
        )

def test_snapping_invalid_coordinates(initialized_engine):
    # NaN check
    with pytest.raises(InvalidCoordinatesError):
        initialized_engine.snap_coordinate(lat=float("nan"), lon=90.3742)

    # Infinite check
    with pytest.raises(InvalidCoordinatesError):
        initialized_engine.snap_coordinate(lat=23.7461, lon=float("inf"))

    # Out of latitude range [-90, 90]
    with pytest.raises(InvalidCoordinatesError):
        initialized_engine.snap_coordinate(lat=150.0, lon=90.3742)

def test_haversine_accuracy():
    # Test distance between (0, 0) and (0, 1 degree) -> ~111.19 km = 111195 m
    dist = SpatialNodeIndexer.haversine_distance(0.0, 0.0, 0.0, 1.0)
    assert 111000 <= dist <= 112000

