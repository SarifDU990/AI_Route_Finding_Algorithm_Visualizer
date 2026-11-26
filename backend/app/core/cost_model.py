from enum import Enum
from typing import Dict, Any, Optional

class CostObjective(str, Enum):
    DISTANCE = "DISTANCE"
    TIME = "TIME"
    GENERALIZED = "GENERALIZED"

class EdgeCostCalculator:
    """
    Computes rigorous edge traversal costs for the road network graph.
    Supports:
    1. Distance (meters)
    2. Travel Time (seconds, factoring in base speeds and traffic congestion multipliers)
    3. Generalized Cost (composite of travel time, distance friction, and road penalties)
    """

    @staticmethod
    def calculate_cost(
        edge_data: Dict[str, Any],
        objective: CostObjective = CostObjective.DISTANCE,
        alpha_time_weight: float = 1.0,
        beta_distance_weight: float = 0.001,
    ) -> float:
        """
        Calculates the non-negative scalar traversal cost for an edge.
        If the edge is marked blocked, returns infinity.
        """
        # Blocked road check
        if edge_data.get("is_blocked", False):
            return float("inf")

        length_m = float(edge_data.get("length", 0.0))
        if length_m < 0:
            length_m = 0.0

        if objective == CostObjective.DISTANCE:
            return round(length_m, 2)

        # Base speed in km/h -> m/s
        base_speed_kph = float(edge_data.get("base_speed_kph", 20.0))
        if base_speed_kph <= 0:
            base_speed_kph = 20.0

        # Traffic multiplier (>= 1.0)
        traffic_multiplier = float(edge_data.get("traffic_multiplier", 1.0))
        if traffic_multiplier < 1.0:
            traffic_multiplier = 1.0

        # Effective speed in m/s: v_base / multiplier
        effective_speed_kph = base_speed_kph / traffic_multiplier
        effective_speed_mps = max(effective_speed_kph / 3.6, 0.1)  # At least 0.1 m/s to prevent division by zero

        # Travel time in seconds: distance / effective_speed
        travel_time_sec = length_m / effective_speed_mps

        if objective == CostObjective.TIME:
            return round(travel_time_sec, 2)

        elif objective == CostObjective.GENERALIZED:
            penalty = float(edge_data.get("penalty", 0.0))
            if penalty < 0:
                penalty = 0.0
            gen_cost = (alpha_time_weight * travel_time_sec) + (beta_distance_weight * length_m) + penalty
            return round(gen_cost, 2)

        return round(length_m, 2)

