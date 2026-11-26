import pytest
from app.core.cost_model import CostObjective, EdgeCostCalculator

def test_distance_cost():
    edge = {"length": 150.45, "base_speed_kph": 30.0, "traffic_multiplier": 1.0}
    cost = EdgeCostCalculator.calculate_cost(edge, objective=CostObjective.DISTANCE)
    assert cost == 150.45

def test_travel_time_cost():
    # 100 meters at 36 km/h (10 m/s) with 1.0x traffic multiplier -> 10.0 seconds
    edge = {"length": 100.0, "base_speed_kph": 36.0, "traffic_multiplier": 1.0}
    cost = EdgeCostCalculator.calculate_cost(edge, objective=CostObjective.TIME)
    assert cost == 10.0

def test_travel_time_with_traffic_multiplier():
    # 100 meters at 36 km/h with 2.0x traffic multiplier (effective 18 km/h = 5 m/s) -> 20.0 seconds
    edge = {"length": 100.0, "base_speed_kph": 36.0, "traffic_multiplier": 2.0}
    cost = EdgeCostCalculator.calculate_cost(edge, objective=CostObjective.TIME)
    assert cost == 20.0

def test_generalized_cost():
    edge = {"length": 100.0, "base_speed_kph": 36.0, "traffic_multiplier": 1.0, "penalty": 5.0}
    # time = 10s, distance component = 0.001 * 100 = 0.1, penalty = 5.0 -> 15.1
    cost = EdgeCostCalculator.calculate_cost(
        edge,
        objective=CostObjective.GENERALIZED,
        alpha_time_weight=1.0,
        beta_distance_weight=0.001
    )
    assert cost == 15.1

def test_blocked_edge_returns_infinity():
    edge = {"length": 100.0, "base_speed_kph": 30.0, "is_blocked": True}
    assert EdgeCostCalculator.calculate_cost(edge, objective=CostObjective.DISTANCE) == float("inf")
    assert EdgeCostCalculator.calculate_cost(edge, objective=CostObjective.TIME) == float("inf")
    assert EdgeCostCalculator.calculate_cost(edge, objective=CostObjective.GENERALIZED) == float("inf")

def test_negative_or_missing_attributes_handled_safely():
    edge = {}
    cost = EdgeCostCalculator.calculate_cost(edge, objective=CostObjective.DISTANCE)
    assert cost == 0.0
    cost_time = EdgeCostCalculator.calculate_cost(edge, objective=CostObjective.TIME)
    assert cost_time == 0.0

