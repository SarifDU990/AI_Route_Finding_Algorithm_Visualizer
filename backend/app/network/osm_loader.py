import os
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Tuple, List, Optional
import networkx as nx
import osmnx as ox
from osmnx.graph import _create_graph

from app.config import ROAD_NETWORKS_DIR

# Default speed limits (km/h) for Dhaka urban road types
DHAKA_SPEED_LIMITS_KPH = {
    "trunk": 50.0,
    "trunk_link": 40.0,
    "primary": 40.0,
    "primary_link": 30.0,
    "secondary": 30.0,
    "secondary_link": 25.0,
    "tertiary": 25.0,
    "tertiary_link": 20.0,
    "residential": 20.0,
    "living_street": 15.0,
    "unclassified": 20.0,
    "service": 15.0,
}
DEFAULT_SPEED_KPH = 20.0

# Dhanmondi Study Area Bounding Box
DHANMONDI_BBOX = {
    "south": 23.7340,
    "west": 90.3660,
    "north": 23.7580,
    "east": 90.3860,
    "center_lat": 23.7461,
    "center_lon": 90.3742
}

class OSMNetworkLoader:
    def __init__(self, area_name: str = "dhanmondi", data_dir: Path = ROAD_NETWORKS_DIR):
        self.area_name = area_name.lower().replace(" ", "_")
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.raw_overpass_file = self.data_dir / f"{self.area_name}_overpass_raw.json"
        self.graphml_file = self.data_dir / f"{self.area_name}.graphml"
        self.metadata_file = self.data_dir / f"{self.area_name}_metadata.json"
        self.nodes_file = self.data_dir / f"{self.area_name}_nodes.json"
        self.edges_file = self.data_dir / f"{self.area_name}_edges.json"
        self.geojson_file = self.data_dir / f"{self.area_name}_geojson.json"

    def is_cached(self) -> bool:
        """Check if all required processed files exist on disk."""
        return (
            self.metadata_file.exists()
            and self.nodes_file.exists()
            and self.edges_file.exists()
            and self.geojson_file.exists()
            and self.graphml_file.exists()
        )

    def extract_and_process(self, force_reload: bool = False) -> Tuple[nx.MultiDiGraph, Dict[str, Any]]:
        """
        Loads graph from cache if available, or constructs it from raw OSM data,
        processes attributes, calculates graph diagnostics, and writes cache files.
        """
        if not force_reload and self.is_cached():
            print(f"[OSMNetworkLoader] Loading cached road network for '{self.area_name}' from disk...")
            with open(self.metadata_file, "r", encoding="utf-8") as f:
                metadata = json.load(f)
            G = ox.load_graphml(self.graphml_file)
            return G, metadata

        print(f"[OSMNetworkLoader] Processing OSM road network for '{self.area_name}'...")

        # 1. Obtain Overpass raw elements
        if self.raw_overpass_file.exists():
            with open(self.raw_overpass_file, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
        else:
            raw_data = self._download_overpass_data()
            with open(self.raw_overpass_file, "w", encoding="utf-8") as f:
                json.dump(raw_data, f, ensure_ascii=False)

        # 2. Build MultiDiGraph from raw Overpass elements (preserving directionality)
        G = _create_graph([raw_data], bidirectional=False)
        G = ox.distance.add_edge_lengths(G)

        # 3. Process, normalize attributes, and compute travel times
        nodes_list, edges_list, geojson_features = self._process_graph_elements(G)

        # 4. Compute comprehensive academic graph diagnostics
        metadata = self._compute_diagnostics(G, nodes_list, edges_list)

        # 5. Persist processed artifacts
        print(f"[OSMNetworkLoader] Saving graph cache files to {self.data_dir}...")
        ox.save_graphml(G, self.graphml_file)

        with open(self.metadata_file, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

        with open(self.nodes_file, "w", encoding="utf-8") as f:
            json.dump(nodes_list, f, ensure_ascii=False)

        with open(self.edges_file, "w", encoding="utf-8") as f:
            json.dump(edges_list, f, ensure_ascii=False)

        geojson_collection = {
            "type": "FeatureCollection",
            "features": geojson_features
        }
        with open(self.geojson_file, "w", encoding="utf-8") as f:
            json.dump(geojson_collection, f, ensure_ascii=False)

        print(f"[OSMNetworkLoader] Phase 2 network processing complete: {len(nodes_list)} nodes, {len(edges_list)} edges.")
        return G, metadata

    def _download_overpass_data(self) -> Dict[str, Any]:
        """Queries Overpass API with retry and mirror fallback."""
        import requests
        bbox = DHANMONDI_BBOX
        query = f"""[out:json][timeout:30];
(
  way["highway"]({bbox['south']},{bbox['west']},{bbox['north']},{bbox['east']});
  node(w);
);
out body;
"""
        headers = {"User-Agent": "DhakaAIRouteVisualizer/1.0 (University of Dhaka Academic Project)"}
        endpoints = [
            "https://overpass-api.de/api/interpreter",
            "https://lz4.overpass-api.de/api/interpreter",
            "https://overpass.osm.ch/api/interpreter",
        ]
        last_err = None
        for ep in endpoints:
            try:
                print(f"[OSMNetworkLoader] Querying Overpass endpoint: {ep}...")
                resp = requests.post(ep, data={"data": query}, headers=headers, timeout=30)
                if resp.status_code == 200:
                    data = resp.json()
                    if "elements" in data and len(data["elements"]) > 0:
                        return data
            except Exception as e:
                last_err = e
                print(f"[OSMNetworkLoader] Endpoint {ep} failed: {e}")
        raise RuntimeError(f"Failed to query all Overpass endpoints. Last error: {last_err}")

    def _process_graph_elements(
        self, G: nx.MultiDiGraph
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Normalizes node and edge attributes, assigns base speeds and geometries."""
        nodes_list = []
        for n, data in G.nodes(data=True):
            lat = float(data.get("y", data.get("lat", 0.0)))
            lon = float(data.get("x", data.get("lon", 0.0)))
            deg = G.degree(n)
            street_count = int(data.get("street_count", deg))
            node_record = {
                "id": int(n),
                "lat": lat,
                "lon": lon,
                "street_count": street_count,
                "degree": deg
            }
            nodes_list.append(node_record)

        edges_list = []
        geojson_features = []

        for u, v, k, data in G.edges(keys=True, data=True):
            edge_id = f"{u}_{v}_{k}"
            length_m = float(data.get("length", 0.0))
            if length_m <= 0:
                # Fallback to straight line distance if 0
                u_node = G.nodes[u]
                v_node = G.nodes[v]
                length_m = ox.distance.great_circle(
                    u_node["y"], u_node["x"], v_node["y"], v_node["x"]
                )
                data["length"] = length_m

            # Highway / Road type
            hw = data.get("highway", "residential")
            road_type = hw[0] if isinstance(hw, list) else str(hw)

            # Name (safe string)
            raw_name = data.get("name", "Unnamed Road")
            if isinstance(raw_name, list):
                name = " / ".join(str(item) for item in raw_name)
            elif raw_name is None:
                name = "Unnamed Road"
            else:
                name = str(raw_name)

            # Oneway tag
            oneway = bool(data.get("oneway", False))

            # Speed calculation
            speed_kph = DHAKA_SPEED_LIMITS_KPH.get(road_type, DEFAULT_SPEED_KPH)
            # Check if explicit maxspeed is defined
            raw_maxspeed = data.get("maxspeed")
            if raw_maxspeed:
                try:
                    val = str(raw_maxspeed).split()[0]
                    speed_kph = float(val)
                except Exception:
                    pass

            base_speed_mps = max(speed_kph / 3.6, 1.0)
            base_travel_time_sec = round(length_m / base_speed_mps, 2)

            # Extract curve geometry or construct straight line
            geom = data.get("geometry")
            if geom is not None:
                coords = [[float(pt[0]), float(pt[1])] for pt in geom.coords]  # [lon, lat]
            else:
                u_node = G.nodes[u]
                v_node = G.nodes[v]
                coords = [
                    [float(u_node["x"]), float(u_node["y"])],
                    [float(v_node["x"]), float(v_node["y"])],
                ]

            edge_record = {
                "id": edge_id,
                "u": int(u),
                "v": int(v),
                "key": int(k),
                "name": name,
                "road_type": road_type,
                "length": round(length_m, 2),
                "oneway": oneway,
                "base_speed_kph": speed_kph,
                "base_travel_time": base_travel_time_sec,
                "lanes": str(data.get("lanes", "1")),
                "maxspeed": str(raw_maxspeed) if raw_maxspeed else f"{speed_kph} km/h",
                "is_blocked": False,
                "traffic_level": "FREE_FLOW",
                "traffic_multiplier": 1.0
            }
            edges_list.append(edge_record)

            # GeoJSON Feature
            geojson_feature = {
                "type": "Feature",
                "id": edge_id,
                "geometry": {
                    "type": "LineString",
                    "coordinates": coords
                },
                "properties": {
                    "id": edge_id,
                    "u": int(u),
                    "v": int(v),
                    "name": name,
                    "road_type": road_type,
                    "length": round(length_m, 2),
                    "base_speed_kph": speed_kph,
                    "base_travel_time": base_travel_time_sec,
                    "oneway": oneway
                }
            }
            geojson_features.append(geojson_feature)

        return nodes_list, edges_list, geojson_features

    def _compute_diagnostics(
        self, G: nx.MultiDiGraph, nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Calculates topological and connectivity metrics required for academic validation."""
        total_nodes = len(nodes)
        total_edges = len(edges)

        # Parallel edges count
        edge_pairs: Dict[Tuple[int, int], int] = {}
        for e in edges:
            pair = (e["u"], e["v"])
            edge_pairs[pair] = edge_pairs.get(pair, 0) + 1
        parallel_count = sum(1 for count in edge_pairs.values() if count > 1)

        # One-way vs Two-way
        oneway_count = sum(1 for e in edges if e["oneway"])
        twoway_count = total_edges - oneway_count

        # Total length
        total_length_m = sum(e["length"] for e in edges)
        total_length_km = round(total_length_m / 1000.0, 2)

        # Component connectivity
        wcc_count = nx.number_weakly_connected_components(G)
        scc_list = list(nx.strongly_connected_components(G))
        scc_count = len(scc_list)
        largest_scc = max(scc_list, key=len) if scc_list else set()
        largest_scc_nodes = len(largest_scc)

        # Edges in largest SCC
        largest_scc_edges = sum(1 for u, v, k in G.edges(keys=True) if u in largest_scc and v in largest_scc)

        # Average node degree
        avg_degree = round(sum(n["degree"] for n in nodes) / max(total_nodes, 1), 2)

        # Actual geographic bounds
        lats = [n["lat"] for n in nodes]
        lons = [n["lon"] for n in nodes]
        bbox_actual = {
            "south": min(lats),
            "north": max(lats),
            "west": min(lons),
            "east": max(lons)
        }

        metadata = {
            "study_area": "Dhanmondi",
            "city": "Dhaka",
            "country": "Bangladesh",
            "extraction_date": datetime.now(timezone.utc).isoformat(),
            "source": "OpenStreetMap via OSMnx",
            "center": {
                "lat": DHANMONDI_BBOX["center_lat"],
                "lon": DHANMONDI_BBOX["center_lon"]
            },
            "statistics": {
                "total_nodes": total_nodes,
                "total_directed_edges": total_edges,
                "parallel_edges_count": parallel_count,
                "oneway_edges_count": oneway_count,
                "twoway_edges_count": twoway_count,
                "total_road_length_meters": round(total_length_m, 2),
                "total_road_length_km": total_length_km,
                "weakly_connected_components": wcc_count,
                "strongly_connected_components": scc_count,
                "largest_scc_nodes": largest_scc_nodes,
                "largest_scc_edges": largest_scc_edges,
                "avg_node_degree": avg_degree,
                "bounding_box": bbox_actual,
                "crs": "EPSG:4326 (WGS84)"
            }
        }
        return metadata

    def load_cached_nodes(self) -> List[Dict[str, Any]]:
        with open(self.nodes_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_cached_edges(self) -> List[Dict[str, Any]]:
        with open(self.edges_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_cached_geojson(self) -> Dict[str, Any]:
        with open(self.geojson_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_cached_metadata(self) -> Dict[str, Any]:
        with open(self.metadata_file, "r", encoding="utf-8") as f:
            return json.load(f)

