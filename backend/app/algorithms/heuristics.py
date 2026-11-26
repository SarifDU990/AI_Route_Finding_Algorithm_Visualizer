import math
from typing import Dict, Any, Optional
from app.core.cost_model import CostObjective

# Conservative maximum upper-bound speed in Dhaka road network (m/s)
# 60.0 km/h = 16.6667 m/s (exceeds all standard Dhaka municipal limits: 50 km/h primary, 25-40 km/h secondary/local)
MAX_NETWORK_SPEED_MPS: float = 60.0 / 3.6  # 16.6667 m/s

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Computes great-circle surface distance in meters between two WGS84 GPS coordinates.
    Admissibility: On a sphere, the great circle path is the infimum of all possible surface
    curves connecting two coordinates. Since road segments must traverse the surface,
    the Euclidean/spherical straight-line distance is guaranteed to be <= actual road path distance.
    """
    R = 6371000.0  # Earth's mean radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (math.sin(delta_phi / 2.0) ** 2 +
         math.cos(phi1) * math.cos(phi2) * (math.sin(delta_lambda / 2.0) ** 2))
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c

class HeuristicCalculator:
    """
    Provides mathematically justified, strictly admissible and consistent heuristics
    for A* and Weighted A* across Distance, Travel Time, and Generalized Cost.
    """

    @staticmethod
    def calculate(
        node_data: Dict[str, Any],
        goal_data: Dict[str, Any],
        objective: CostObjective,
        alpha_time_weight: float = 1.0,
        beta_distance_weight: float = 0.001
    ) -> float:
        """
        Calculates admissible heuristic estimate h(n) from node to goal.
        
        Guarantees:
        1. Distance:
           h_dist(n) = haversine(n, goal) <= h*(n) [Great-circle surface lower bound]
        2. Travel Time:
           h_time(n) = haversine(n, goal) / MAX_NETWORK_SPEED_MPS <= h*(n)
           [Since MAX_NETWORK_SPEED_MPS (16.67 m/s) >= max edge speed in graph (13.89 m/s)]
        3. Generalized Cost:
           h_gen(n) = alpha_time_weight * h_time(n) + beta_distance_weight * h_dist(n) <= h*(n)
           [Positive linear combination of admissible lower bounds with matching cost coefficients]
        """
        lat1 = float(node_data.get("lat", node_data.get("y", 0.0)))
        lon1 = float(node_data.get("lon", node_data.get("x", 0.0)))
        lat2 = float(goal_data.get("lat", goal_data.get("y", 0.0)))
        lon2 = float(goal_data.get("lon", goal_data.get("x", 0.0)))

        # Straight-line great circle distance in meters
        dist_m = haversine_distance(lat1, lon1, lat2, lon2)

        if objective == CostObjective.DISTANCE:
            # Strictly admissible: actual road distance >= straight line geodesic
            return dist_m

        elif objective == CostObjective.TIME:
            # Strictly admissible: minimum travel time occurs when moving at max possible speed v_max
            # travel_time = sum(length_i / speed_i) >= sum(length_i / v_max) >= dist_m / v_max
            return dist_m / MAX_NETWORK_SPEED_MPS

        elif objective == CostObjective.GENERALIZED:
            # Matches EdgeCostCalculator.calculate_cost:
            # cost = alpha_time_weight * travel_time_sec + beta_distance_weight * length_m + penalty
            if alpha_time_weight >= 0.0 and beta_distance_weight >= 0.0:
                h_dist = dist_m
                h_time = dist_m / MAX_NETWORK_SPEED_MPS
                return (alpha_time_weight * h_time) + (beta_distance_weight * h_dist)
            else:
                return 0.0

        return 0.0

