from typing import Dict, Type, List, Any
from app.algorithms.base import BaseSearchAlgorithm
from app.algorithms.bfs import BreadthFirstSearch
from app.algorithms.dfs import DepthFirstSearch
from app.algorithms.ucs import UniformCostSearch
from app.algorithms.ids import IterativeDeepeningSearch
from app.algorithms.astar import AStarSearch
from app.algorithms.weighted_astar import WeightedAStarSearch

ALGORITHM_REGISTRY: Dict[str, Type[BaseSearchAlgorithm]] = {
    "BFS": BreadthFirstSearch,
    "DFS": DepthFirstSearch,
    "UCS": UniformCostSearch,
    "IDS": IterativeDeepeningSearch,
    "ASTAR": AStarSearch,
    "WEIGHTED_ASTAR": WeightedAStarSearch
}

ALGORITHM_METADATA: Dict[str, Dict[str, Any]] = {
    "BFS": {
        "id": "BFS",
        "name": "Breadth-First Search",
        "category": "Uninformed",
        "frontier_type": "FIFO Queue",
        "time_complexity": "O(V + E)",
        "space_complexity": "O(V)",
        "completeness": "Complete on finite graphs",
        "optimality": "Hop-optimal (minimum road segments)",
        "description": "Explores road intersections level by level. Guarantees the path with fewest intersections."
    },
    "DFS": {
        "id": "DFS",
        "name": "Depth-First Search",
        "category": "Uninformed",
        "frontier_type": "LIFO Stack",
        "time_complexity": "O(V + E)",
        "space_complexity": "O(V)",
        "completeness": "Complete with visited set",
        "optimality": "Not guaranteed",
        "description": "Explores deep into road corridors before backtracking. Rapid exploration with no optimality guarantee."
    },
    "UCS": {
        "id": "UCS",
        "name": "Uniform Cost Search (Dijkstra)",
        "category": "Uninformed",
        "frontier_type": "Min-Priority Queue by g(n)",
        "time_complexity": "O((V + E) log V)",
        "space_complexity": "O(V)",
        "completeness": "Complete for edge costs >= epsilon > 0",
        "optimality": "Cost-optimal (minimum total distance/time)",
        "description": "Expands nodes in order of cumulative path cost g(n). Guarantees the absolute lowest-cost path."
    },
    "IDS": {
        "id": "IDS",
        "name": "Iterative Deepening Search",
        "category": "Uninformed",
        "frontier_type": "Recursive / Iterative LIFO Stack",
        "time_complexity": "O(b^d)",
        "space_complexity": "O(b * d)",
        "completeness": "Complete",
        "optimality": "Hop-optimal (minimum road segments)",
        "description": "Combines DFS space efficiency with BFS hop-optimality by progressively increasing depth bounds."
    },
    "ASTAR": {
        "id": "ASTAR",
        "name": "A* Search",
        "category": "Informed",
        "frontier_type": "Min-Priority Queue by f(n) = g(n) + h(n)",
        "time_complexity": "O((V + E) log V) worst case; O(b^d) directed",
        "space_complexity": "O(V)",
        "completeness": "Complete",
        "optimality": "Cost-optimal with admissible heuristic",
        "description": "Guides search toward destination using geodesic lower-bound heuristics while guaranteeing cost optimality."
    },
    "WEIGHTED_ASTAR": {
        "id": "WEIGHTED_ASTAR",
        "name": "Weighted A* Search",
        "category": "Informed",
        "frontier_type": "Min-Priority Queue by f_w(n) = g(n) + w * h(n)",
        "time_complexity": "Sub-exponential; expands significantly fewer states",
        "space_complexity": "O(V)",
        "completeness": "Complete",
        "optimality": "Bounded sub-optimal: Cost <= w * Cost*",
        "description": "Inflates heuristic by factor w >= 1.0 to accelerate goal convergence within a provable cost bound."
    }
}

def get_algorithm(algorithm_id: str) -> BaseSearchAlgorithm:
    """Instantiates the requested search algorithm by ID."""
    key = algorithm_id.strip().upper()
    if key not in ALGORITHM_REGISTRY:
        valid_keys = ", ".join(ALGORITHM_REGISTRY.keys())
        raise ValueError(f"Unknown algorithm '{algorithm_id}'. Valid options: {valid_keys}")
    return ALGORITHM_REGISTRY[key]()

def list_algorithms() -> List[Dict[str, Any]]:
    """Returns academic metadata for all supported search algorithms."""
    return list(ALGORITHM_METADATA.values())

