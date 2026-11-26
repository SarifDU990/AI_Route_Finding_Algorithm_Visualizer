from typing import Dict, Any, List, Optional, Tuple
import networkx as nx
from app.network.osm_loader import OSMNetworkLoader
from app.network.spatial_indexer import SpatialNodeIndexer
from app.core.cost_model import CostObjective, EdgeCostCalculator

class RoadGraphEngine:
    """
    Core Graph Engine providing an academic abstraction over the OpenStreetMap road network.
    Preserves directed MultiDiGraph semantics, parallel edges, one-way constraints,
    spatial k-d tree snapping, and multi-objective edge cost evaluations.
    """
    _instance: Optional["RoadGraphEngine"] = None

    def __init__(self, area_name: str = "dhanmondi"):
        self.area_name = area_name
        self.loader = OSMNetworkLoader(area_name=area_name)
        self.graph: Optional[nx.MultiDiGraph] = None
        self.metadata: Optional[Dict[str, Any]] = None
        
        # Indexed in-memory tables
        self.nodes_dict: Dict[int, Dict[str, Any]] = {}
        self.edges_dict: Dict[str, Dict[str, Any]] = {}
        self.outgoing_adjacency: Dict[int, List[Dict[str, Any]]] = {}
        self.parallel_edges_map: Dict[Tuple[int, int], List[Dict[str, Any]]] = {}
        
        # Spatial snapping indexer
        self.spatial_indexer = SpatialNodeIndexer(target_crs="EPSG:32646")
        self.is_ready = False

    @classmethod
    def get_instance(cls, area_name: str = "dhanmondi") -> "RoadGraphEngine":
        if cls._instance is None:
            cls._instance = cls(area_name=area_name)
        return cls._instance

    def initialize(self, force_reload: bool = False):
        """Loads or parses the road network and builds spatial and adjacency indexes."""
        if self.is_ready and not force_reload:
            return

        print(f"[RoadGraphEngine] Initializing graph engine for '{self.area_name}'...")
        if not force_reload and self.loader.is_cached():
            self.metadata = self.loader.load_cached_metadata()
        else:
            self.graph, self.metadata = self.loader.extract_and_process(force_reload=force_reload)
        nodes_list = self.loader.load_cached_nodes()
        edges_list = self.loader.load_cached_edges()

        # Build node dictionary
        self.nodes_dict = {n["id"]: n for n in nodes_list}

        # Build edge dictionary and directed outgoing adjacency list
        self.edges_dict = {}
        self.outgoing_adjacency = {n["id"]: [] for n in nodes_list}
        self.parallel_edges_map = {}

        for edge in edges_list:
            edge_id = edge["id"]
            u = edge["u"]
            v = edge["v"]
            self.edges_dict[edge_id] = edge

            # Outgoing adjacency list for directed traversal
            if u in self.outgoing_adjacency:
                self.outgoing_adjacency[u].append(edge)
            else:
                self.outgoing_adjacency[u] = [edge]

            # Track parallel edges (same u and v, multiple keys)
            pair = (u, v)
            if pair in self.parallel_edges_map:
                self.parallel_edges_map[pair].append(edge)
            else:
                self.parallel_edges_map[pair] = [edge]

        # Build spatial 2D cKDTree for instant coordinate snapping
        self.spatial_indexer.build_index(nodes_list)

        self.is_ready = True
        print(f"[RoadGraphEngine] Ready: {len(self.nodes_dict)} nodes, {len(self.edges_dict)} directed edges.")

    def get_node(self, node_id: int) -> Optional[Dict[str, Any]]:
        """Returns node information by unique OSM node ID."""
        if not self.is_ready:
            self.initialize()
        return self.nodes_dict.get(node_id)

    def get_edge(self, edge_id: str) -> Optional[Dict[str, Any]]:
        """Returns edge information by unique edge ID (u_v_k)."""
        if not self.is_ready:
            self.initialize()
        return self.edges_dict.get(edge_id)

    def get_parallel_edges(self, u: int, v: int) -> List[Dict[str, Any]]:
        """Returns all directed edges connecting u to v (handling multi-edges)."""
        if not self.is_ready:
            self.initialize()
        return self.parallel_edges_map.get((u, v), [])

    def get_outgoing_edges(self, node_id: int) -> List[Dict[str, Any]]:
        """
        Returns all valid outgoing directed road segments from node_id.
        Respects one-way street constraints by returning only forward edges.
        """
        if not self.is_ready:
            self.initialize()
        return self.outgoing_adjacency.get(node_id, [])

    def get_neighbors(
        self,
        node_id: int,
        objective: CostObjective = CostObjective.DISTANCE
    ) -> List[Dict[str, Any]]:
        """
        Retrieves all valid successors for directed graph traversal.
        Each item contains target node ID, edge ID, geometry, length, and objective cost.
        """
        outgoing = self.get_outgoing_edges(node_id)
        results = []
        for edge in outgoing:
            cost = EdgeCostCalculator.calculate_cost(edge, objective=objective)
            # Exclude blocked roads if cost is infinity
            is_blocked = edge.get("is_blocked", False) or cost == float("inf")
            results.append({
                "edge_id": edge["id"],
                "target_node_id": edge["v"],
                "key": edge["key"],
                "name": edge.get("name", "Unnamed Road"),
                "road_type": edge.get("road_type", "residential"),
                "length": edge.get("length", 0.0),
                "base_speed_kph": edge.get("base_speed_kph", 20.0),
                "base_travel_time": edge.get("base_travel_time", 0.0),
                "oneway": edge.get("oneway", False),
                "is_blocked": is_blocked,
                "cost": cost
            })
        return results

    def snap_coordinate(
        self,
        lat: float,
        lon: float,
        max_distance_meters: float = 1000.0
    ) -> Dict[str, Any]:
        """Snaps an arbitrary GPS coordinate to the nearest road-network node."""
        if not self.is_ready:
            self.initialize()
        return self.spatial_indexer.snap_coordinate(
            lat=lat,
            lon=lon,
            max_distance_meters=max_distance_meters
        )

    def calculate_cost(
        self,
        edge_data: Dict[str, Any],
        objective: CostObjective = CostObjective.DISTANCE
    ) -> float:
        """Calculates scalar cost for a given edge under the selected objective."""
        return EdgeCostCalculator.calculate_cost(edge_data, objective=objective)

    def get_repeated_uv_pairs_count(self) -> int:
        """Calculates and returns the exact number of repeated (u, v) pairs."""
        if not self.is_ready:
            self.initialize()
        return sum(1 for edges in self.parallel_edges_map.values() if len(edges) > 1)

# Global singleton
graph_engine = RoadGraphEngine.get_instance()

