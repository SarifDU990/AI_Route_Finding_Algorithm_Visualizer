import math
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
import pyproj
from scipy.spatial import cKDTree

class SnappingError(Exception):
    """Base exception for snapping failures."""
    pass

class InvalidCoordinatesError(SnappingError):
    """Raised when coordinates are NaN, None, or geographically invalid."""
    pass

class SnappingOutOfBoundsError(SnappingError):
    """Raised when the nearest graph node exceeds the maximum allowable snapping distance."""
    pass

class SpatialNodeIndexer:
    """
    High-performance spatial snapping engine.
    Uses pyproj to project WGS84 GPS coordinates into UTM Zone 46N (EPSG:32646) planar meters,
    and indexes nodes with a scipy.spatial.cKDTree for O(log N) nearest-intersection resolution.
    """

    def __init__(self, target_crs: str = "EPSG:32646"):
        self.target_crs = target_crs
        self.transformer = pyproj.Transformer.from_crs("EPSG:4326", target_crs, always_xy=True)
        self.tree: Optional[cKDTree] = None
        self.node_ids: List[int] = []
        self.node_coords_wgs84: List[Tuple[float, float]] = []  # (lat, lon)
        self.node_coords_utm: Optional[np.ndarray] = None       # (N, 2) array of [x, y]
        self.is_indexed = False

    def build_index(self, nodes: List[Dict[str, Any]]):
        """Builds the 2D spatial cKDTree from a collection of node dictionaries."""
        if not nodes:
            self.tree = None
            self.node_ids = []
            self.node_coords_wgs84 = []
            self.node_coords_utm = None
            self.is_indexed = False
            return

        valid_nodes = []
        utm_points = []
        wgs84_coords = []
        node_ids = []

        for node in nodes:
            lat = node.get("lat")
            lon = node.get("lon")
            node_id = node.get("id")
            if lat is None or lon is None or node_id is None:
                continue
            if math.isnan(lat) or math.isnan(lon):
                continue

            # Project (lon, lat) -> (utm_x, utm_y)
            x, y = self.transformer.transform(float(lon), float(lat))
            utm_points.append([x, y])
            wgs84_coords.append((float(lat), float(lon)))
            node_ids.append(int(node_id))

        if not utm_points:
            raise SnappingError("No valid geographic nodes available to construct spatial index.")

        self.node_coords_utm = np.array(utm_points, dtype=np.float64)
        self.tree = cKDTree(self.node_coords_utm)
        self.node_ids = node_ids
        self.node_coords_wgs84 = wgs84_coords
        self.is_indexed = True
        print(f"[SpatialNodeIndexer] Constructed 2D cKDTree with {len(self.node_ids)} nodes (CRS: {self.target_crs}).")

    def snap_coordinate(
        self,
        lat: float,
        lon: float,
        max_distance_meters: float = 1000.0
    ) -> Dict[str, Any]:
        """
        Finds the nearest road-network intersection node to the specified (lat, lon).
        Returns snapped node ID, exact coordinates, snapping distance in meters,
        and original clicked coordinates.
        """
        if not self.is_indexed or self.tree is None:
            raise SnappingError("Spatial index is not initialized or road graph is empty.")

        # Coordinate sanity checks
        if lat is None or lon is None:
            raise InvalidCoordinatesError("Latitude and longitude must not be None.")
        try:
            lat = float(lat)
            lon = float(lon)
        except (ValueError, TypeError):
            raise InvalidCoordinatesError("Coordinates must be valid numerical values.")

        if math.isnan(lat) or math.isnan(lon) or math.isinf(lat) or math.isinf(lon):
            raise InvalidCoordinatesError("Coordinates cannot be NaN or infinite.")

        if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lon <= 180.0):
            raise InvalidCoordinatesError(f"Coordinates ({lat}, {lon}) are outside valid GPS domain bounds.")

        # Transform query coordinate to UTM Zone 46N
        query_x, query_y = self.transformer.transform(lon, lat)

        # O(log N) nearest neighbor search
        dist_projected_m, idx = self.tree.query([query_x, query_y], k=1)
        dist_projected_m = float(dist_projected_m)

        snapped_node_id = self.node_ids[idx]
        snapped_lat, snapped_lon = self.node_coords_wgs84[idx]

        # Calculate high-precision Haversine distance in meters
        dist_haversine_m = self.haversine_distance(lat, lon, snapped_lat, snapped_lon)

        # Use projected distance (or haversine) to enforce max snapping threshold
        effective_dist_m = round(dist_projected_m, 2)

        if max_distance_meters is not None and effective_dist_m > max_distance_meters:
            raise SnappingOutOfBoundsError(
                f"Nearest road node #{snapped_node_id} is {effective_dist_m}m away, "
                f"which exceeds the maximum threshold of {max_distance_meters}m. "
                f"Please click closer to the Dhanmondi road network."
            )

        return {
            "snapped_node_id": snapped_node_id,
            "node_lat": round(snapped_lat, 7),
            "node_lon": round(snapped_lon, 7),
            "snapping_distance_meters": effective_dist_m,
            "haversine_distance_meters": round(dist_haversine_m, 2),
            "original_lat": round(lat, 7),
            "original_lon": round(lon, 7),
            "utm_x": round(query_x, 2),
            "utm_y": round(query_y, 2)
        }

    @staticmethod
    def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Great-circle distance in meters between two GPS coordinates."""
        R = 6371000.0  # Earth's mean radius in meters
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)

        a = (
            math.sin(delta_phi / 2.0) ** 2
            + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
        )
        c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
        return R * c

