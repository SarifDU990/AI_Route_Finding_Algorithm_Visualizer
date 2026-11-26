from fastapi import APIRouter, HTTPException, Query, status
from typing import Optional

from app.network.graph_service import graph_service
from app.core.graph_engine import graph_engine
from app.core.cost_model import CostObjective
from app.network.spatial_indexer import (
    SnappingError,
    InvalidCoordinatesError,
    SnappingOutOfBoundsError
)
from app.models.schemas import (
    GraphMetadataResponse,
    NodesListResponse,
    EdgesListResponse,
    NodeModel,
    EdgeModel,
    SnapRequest,
    SnapResponse,
    NodeNeighborsResponse,
    GraphEngineHealthResponse,
    GeoJSONFeatureCollection
)

router = APIRouter(prefix="/graph", tags=["Graph Network & Spatial Snapping"])

@router.get("/health", response_model=GraphEngineHealthResponse)
def get_graph_engine_health():
    """Returns operational status of the road graph engine and spatial cKDTree index."""
    if not graph_engine.is_ready:
        graph_engine.initialize()

    return GraphEngineHealthResponse(
        status="operational",
        area=graph_engine.area_name,
        total_nodes=len(graph_engine.nodes_dict),
        total_edges=len(graph_engine.edges_dict),
        spatial_index_ready=graph_engine.spatial_indexer.is_indexed,
        crs=graph_engine.spatial_indexer.target_crs,
        repeated_uv_pairs_count=graph_engine.get_repeated_uv_pairs_count()
    )

@router.get("/metadata", response_model=GraphMetadataResponse)
def get_graph_metadata():
    """Returns metadata, coordinate reference system, and academic graph diagnostics."""
    data = graph_service.get_metadata()
    if not data:
        raise HTTPException(status_code=500, detail="Graph metadata not available")
    return data

@router.post("/snap", response_model=SnapResponse)
def snap_coordinate(request: SnapRequest):
    """
    Snaps an arbitrary GPS location to the nearest valid intersection node on the road network
    using a 2D spatial cKDTree projected in UTM Zone 46N (EPSG:32646) planar coordinates.
    """
    try:
        result = graph_engine.snap_coordinate(
            lat=request.lat,
            lon=request.lon,
            max_distance_meters=request.max_distance_meters or 1000.0
        )
        return SnapResponse(**result)
    except InvalidCoordinatesError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid coordinates: {str(e)}"
        )
    except SnappingOutOfBoundsError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except SnappingError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Snapping error: {str(e)}"
        )

@router.get("/neighbors/{node_id}", response_model=NodeNeighborsResponse)
def get_node_neighbors(
    node_id: int,
    objective: CostObjective = Query(CostObjective.DISTANCE, description="Cost objective for edge weights")
):
    """
    Returns all valid outgoing directed edges and successor nodes from node_id.
    Strictly preserves one-way road restrictions by returning forward edges only.
    """
    node = graph_engine.get_node(node_id)
    if not node:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Node #{node_id} does not exist in the Dhanmondi road graph."
        )

    outgoing = graph_engine.get_neighbors(node_id, objective=objective)
    return NodeNeighborsResponse(
        source_node_id=node_id,
        total_outgoing_edges=len(outgoing),
        outgoing_edges=outgoing
    )

@router.get("/nodes", response_model=NodesListResponse)
def get_nodes(
    limit: Optional[int] = Query(None, ge=1, le=10000, description="Max nodes to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination")
):
    """Returns list of road network intersections/nodes."""
    nodes = graph_service.get_nodes(limit=limit, offset=offset)
    total = len(graph_service.nodes)
    return NodesListResponse(total=total, nodes=nodes)

@router.get("/edges", response_model=EdgesListResponse)
def get_edges(
    limit: Optional[int] = Query(None, ge=1, le=20000, description="Max edges to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination")
):
    """Returns list of road segments/edges with length, speed, and travel time."""
    edges = graph_service.get_edges(limit=limit, offset=offset)
    total = len(graph_service.edges)
    return EdgesListResponse(total=total, edges=edges)

@router.get("/geojson")
def get_geojson():
    """Returns complete road network as a GeoJSON FeatureCollection for Leaflet rendering."""
    geojson_data = graph_service.get_geojson()
    if not geojson_data:
        raise HTTPException(status_code=500, detail="GeoJSON road network not loaded")
    return geojson_data

@router.get("/node/{node_id}", response_model=NodeModel)
def get_single_node(node_id: int):
    """Returns details for a specific intersection node."""
    node = graph_engine.get_node(node_id)
    if not node:
        raise HTTPException(status_code=404, detail=f"Node {node_id} not found")
    return node

@router.get("/edge/{edge_id}", response_model=EdgeModel)
def get_single_edge(edge_id: str):
    """Returns details for a specific road segment edge."""
    edge = graph_engine.get_edge(edge_id)
    if not edge:
        raise HTTPException(status_code=404, detail=f"Edge {edge_id} not found")
    return edge

@router.get("/parallel-edges")
def get_parallel_edges(u: int = Query(...), v: int = Query(...)):
    """Returns all parallel edges directly connecting u to v."""
    edges = graph_engine.get_parallel_edges(u, v)
    return {"u": u, "v": v, "parallel_count": len(edges), "edges": edges}

@router.post("/reload")
def reload_graph(force: bool = False):
    """Reloads or re-extracts the road network and spatial index."""
    graph_service.initialize(force_reload=force)
    graph_engine.initialize(force_reload=force)
    return {
        "status": "reloaded",
        "total_nodes": len(graph_engine.nodes_dict),
        "total_edges": len(graph_engine.edges_dict),
        "repeated_uv_pairs": graph_engine.get_repeated_uv_pairs_count()
    }
