from typing import Dict, Any, List, Optional
import networkx as nx
from app.network.osm_loader import OSMNetworkLoader

class GraphService:
    _instance: Optional["GraphService"] = None

    def __init__(self, area_name: str = "dhanmondi"):
        self.loader = OSMNetworkLoader(area_name=area_name)
        self.graph: Optional[nx.MultiDiGraph] = None
        self.metadata: Optional[Dict[str, Any]] = None
        self.nodes: List[Dict[str, Any]] = []
        self.edges: List[Dict[str, Any]] = []
        self.geojson: Dict[str, Any] = {}
        self.node_lookup: Dict[int, Dict[str, Any]] = {}
        self.edge_lookup: Dict[str, Dict[str, Any]] = {}
        self.is_initialized = False

    @classmethod
    def get_instance(cls, area_name: str = "dhanmondi") -> "GraphService":
        if cls._instance is None:
            cls._instance = cls(area_name=area_name)
        return cls._instance

    def initialize(self, force_reload: bool = False):
        """Initializes the graph service by loading cached JSON artifacts or processing the road network."""
        if self.is_initialized and not force_reload:
            return

        if not force_reload and self.loader.is_cached():
            self.metadata = self.loader.load_cached_metadata()
            self.nodes = self.loader.load_cached_nodes()
            self.edges = self.loader.load_cached_edges()
            self.geojson = self.loader.load_cached_geojson()
        else:
            self.graph, self.metadata = self.loader.extract_and_process(force_reload=force_reload)
            self.nodes = self.loader.load_cached_nodes()
            self.edges = self.loader.load_cached_edges()
            self.geojson = self.loader.load_cached_geojson()

        # Build fast O(1) in-memory lookup dicts
        self.node_lookup = {n["id"]: n for n in self.nodes}
        self.edge_lookup = {e["id"]: e for e in self.edges}
        self.is_initialized = True

    def get_metadata(self) -> Dict[str, Any]:
        if not self.is_initialized:
            self.initialize()
        return self.metadata or {}

    def get_nodes(self, limit: Optional[int] = None, offset: int = 0) -> List[Dict[str, Any]]:
        if not self.is_initialized:
            self.initialize()
        if limit is not None:
            return self.nodes[offset:offset + limit]
        return self.nodes

    def get_edges(self, limit: Optional[int] = None, offset: int = 0) -> List[Dict[str, Any]]:
        if not self.is_initialized:
            self.initialize()
        if limit is not None:
            return self.edges[offset:offset + limit]
        return self.edges

    def get_geojson(self) -> Dict[str, Any]:
        if not self.is_initialized:
            self.initialize()
        return self.geojson

    def get_node(self, node_id: int) -> Optional[Dict[str, Any]]:
        if not self.is_initialized:
            self.initialize()
        return self.node_lookup.get(node_id)

    def get_edge(self, edge_id: str) -> Optional[Dict[str, Any]]:
        if not self.is_initialized:
            self.initialize()
        return self.edge_lookup.get(edge_id)

graph_service = GraphService.get_instance()

