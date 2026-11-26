from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import time

from app.core.cost_model import CostObjective, EdgeCostCalculator
from app.algorithms.metrics import SearchMetrics
from app.algorithms.events import SearchEvent, EventTracer, EventType
 
@dataclass
class SearchResult:
    """
    Standardized result contract returned by all six AI search algorithms.
    """
    algorithm: str
    source: int
    destination: int
    cost_objective: str
    solution_found: bool
    node_path: List[int] = field(default_factory=list)
    edge_path: List[str] = field(default_factory=list)
    total_distance_meters: float = 0.0
    total_travel_time_seconds: float = 0.0
    total_objective_cost: float = 0.0
    metrics: SearchMetrics = field(default_factory=SearchMetrics)
    events: List[SearchEvent] = field(default_factory=list)
    execution_status: str = "SUCCESS"  # "SUCCESS", "NO_PATH_FOUND", "INVALID_INPUT", "DEPTH_EXHAUSTED"

class BaseSearchAlgorithm(ABC):
    """
    Abstract Base Class for all AI graph search algorithms.
    Guarantees deterministic execution, consistent metrics tracking,
    and accurate path reconstruction with full parallel edge awareness.
    """
    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def run(
        self,
        graph_engine: Any,
        source: int,
        destination: int,
        objective: CostObjective = CostObjective.DISTANCE,
        **kwargs
    ) -> SearchResult:
        """
        Executes the search algorithm from source to destination.
        Must be implemented by subclasses without using NetworkX shortest-path routines.
        """
        pass

    def _validate_inputs(self, graph_engine: Any, source: int, destination: int) -> Optional[SearchResult]:
        """Validates source and destination node existence in the road graph."""
        if source not in graph_engine.nodes_dict:
            return SearchResult(
                algorithm=self.name,
                source=source,
                destination=destination,
                cost_objective=CostObjective.DISTANCE.value,
                solution_found=False,
                execution_status=f"Source node #{source} does not exist in graph."
            )
        if destination not in graph_engine.nodes_dict:
            return SearchResult(
                algorithm=self.name,
                source=source,
                destination=destination,
                cost_objective=CostObjective.DISTANCE.value,
                solution_found=False,
                execution_status=f"Destination node #{destination} does not exist in graph."
            )
        return None

    def _reconstruct_path(
        self,
        parent_map: Dict[int, Tuple[int, str]],
        source: int,
        destination: int,
        graph_engine: Any,
        objective: CostObjective
    ) -> Tuple[List[int], List[str], float, float, float]:
        """
        Reconstructs the solution path from source to destination using the parent map.
        
        CRUCIAL:
        parent_map maps node v -> (parent_u, chosen_edge_id).
        By recording the specific edge_id rather than just parent_u, this reconstructs
        the exact traversed road segment, correctly resolving parallel edges between (u, v).
        """
        if source == destination:
            return [source], [], 0.0, 0.0, 0.0

        if destination not in parent_map:
            return [], [], 0.0, 0.0, 0.0

        node_path: List[int] = [destination]
        edge_path: List[str] = []
        curr = destination

        while curr != source:
            if curr not in parent_map:
                # Discontinuity in parent trace
                return [], [], 0.0, 0.0, 0.0

            parent_u, chosen_edge_id = parent_map[curr]
            edge_path.append(chosen_edge_id)
            node_path.append(parent_u)
            curr = parent_u

        node_path.reverse()
        edge_path.reverse()

        # Compute accurate physical route sums
        total_dist = 0.0
        total_time = 0.0
        total_cost = 0.0

        for edge_id in edge_path:
            edge = graph_engine.get_edge(edge_id)
            if edge:
                total_dist += edge.get("length", 0.0)
                base_time = edge.get("base_travel_time", 0.0)
                traffic_mult = edge.get("traffic_multiplier", 1.0)
                total_time += base_time * traffic_mult
                total_cost += EdgeCostCalculator.calculate_cost(edge, objective)

        return (
            node_path,
            edge_path,
            round(total_dist, 2),
            round(total_time, 2),
            round(total_cost, 4)
        )

