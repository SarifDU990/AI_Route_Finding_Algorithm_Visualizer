from dataclasses import dataclass
from typing import Optional

@dataclass
class SearchMetrics:
    """
    Empirical and theoretical metrics collected during AI search algorithm execution.
    All metric definitions are consistent across all six algorithms.
    """
    # Exploration volume
    nodes_discovered: int = 0      # Total nodes added to frontier or visited sets
    unique_nodes_visited: int = 0  # Count of distinct nodes ever explored
    nodes_expanded: int = 0        # Count of nodes popped from frontier and successors examined
    edges_examined: int = 0        # Count of outgoing edges checked during neighbor expansion
    nodes_generated: int = 0       # Total neighbor node instances generated (including revisits)
    revisit_count: int = 0         # Count of times an already-seen node was re-evaluated
    max_frontier_size: int = 0     # Peak memory consumption of frontier / open list

    # Performance
    execution_time_ms: float = 0.0 # High-precision CPU execution time in milliseconds

    # Path quality
    path_length_meters: float = 0.0      # Physical road distance of reconstructed route
    path_travel_time_seconds: float = 0.0# Estimated travel time of reconstructed route
    objective_cost: float = 0.0          # Total cost evaluated according to the chosen objective

    # Academic classification
    solution_found: bool = False
    completeness_status: str = "COMPLETE" # "COMPLETE", "EXHAUSTED", "DEPTH_LIMITED_CUTOFF"
    optimality_guarantee: str = "OPTIMAL" # "OPTIMAL", "SUBOPTIMAL_BOUNDED", "NOT_GUARANTEED"
    optimality_bound_factor: Optional[float] = None # e.g. w for Weighted A*

