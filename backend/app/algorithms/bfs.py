from collections import deque
from typing import Dict, Tuple, Set, Any
import time

from app.core.cost_model import CostObjective
from app.algorithms.base import BaseSearchAlgorithm, SearchResult
from app.algorithms.metrics import SearchMetrics
from app.algorithms.events import EventTracer, EventType

class BreadthFirstSearch(BaseSearchAlgorithm):
    """
    Breadth-First Search (BFS).
    Explores graph level-by-level using a FIFO queue.
    Guarantees the minimum-hop path (shortest route by number of road segments).
    Note: Hop-optimal, but not necessarily cost-optimal for weighted metrics.
    """
    def __init__(self):
        super().__init__(name="Breadth-First Search (BFS)")

    def run(
        self,
        graph_engine: Any,
        source: int,
        destination: int,
        objective: CostObjective = CostObjective.DISTANCE,
        max_events: int = 10000,
        **kwargs
    ) -> SearchResult:
        t_start = time.perf_counter()

        # Validation
        invalid = self._validate_inputs(graph_engine, source, destination)
        if invalid:
            return invalid

        tracer = EventTracer(max_events=max_events)
        metrics = SearchMetrics(
            completeness_status="COMPLETE",
            optimality_guarantee="OPTIMAL_HOPS_ONLY"
        )

        tracer.add_event(EventType.START, node_id=source, depth=0, frontier_size=1)

        # Handle trivial case: source == destination
        if source == destination:
            t_end = time.perf_counter()
            metrics.execution_time_ms = round((t_end - t_start) * 1000, 3)
            metrics.solution_found = True
            metrics.nodes_discovered = 1
            metrics.unique_nodes_visited = 1
            tracer.add_event(EventType.GOAL_FOUND, node_id=source, depth=0, frontier_size=0)
            return SearchResult(
                algorithm=self.name,
                source=source,
                destination=destination,
                cost_objective=objective.value,
                solution_found=True,
                node_path=[source],
                edge_path=[],
                metrics=metrics,
                events=tracer.get_events(),
                execution_status="SUCCESS"
            )

        # FIFO Queue holds tuples: (node_id, depth)
        queue = deque([(source, 0)])
        visited: Set[int] = {source}
        parent_map: Dict[int, Tuple[int, str]] = {}  # v -> (parent_u, edge_id)

        metrics.nodes_discovered = 1
        metrics.unique_nodes_visited = 1
        metrics.max_frontier_size = 1

        goal_reached = False

        while queue:
            metrics.max_frontier_size = max(metrics.max_frontier_size, len(queue))
            u, depth = queue.popleft()
            metrics.nodes_expanded += 1

            tracer.add_event(
                EventType.NODE_EXPANDED,
                node_id=u,
                depth=depth,
                frontier_size=len(queue)
            )

            # Retrieve directed outgoing edges evaluated under objective
            outgoing_edges = graph_engine.get_neighbors(u, objective=objective)
            # Deterministic sorting by target node ID and edge ID
            outgoing_edges.sort(key=lambda e: (e["target_node_id"], e["edge_id"]))

            for edge in outgoing_edges:
                metrics.edges_examined += 1
                metrics.nodes_generated += 1

                # Skip blocked edges (cost == infinity)
                if edge.get("is_blocked", False) or edge.get("cost", 0.0) == float("inf"):
                    continue

                v = edge["target_node_id"]
                edge_id = edge["edge_id"]

                if v not in visited:
                    visited.add(v)
                    metrics.nodes_discovered += 1
                    metrics.unique_nodes_visited += 1
                    parent_map[v] = (u, edge_id)

                    tracer.add_event(
                        EventType.NODE_DISCOVERED,
                        node_id=v,
                        neighbor_id=u,
                        edge_id=edge_id,
                        depth=depth + 1,
                        frontier_size=len(queue) + 1
                    )

                    # Early goal detection on generation (standard BFS optimization)
                    if v == destination:
                        goal_reached = True
                        tracer.add_event(
                            EventType.GOAL_FOUND,
                            node_id=v,
                            neighbor_id=u,
                            edge_id=edge_id,
                            depth=depth + 1,
                            frontier_size=len(queue)
                        )
                        break

                    queue.append((v, depth + 1))
                else:
                    metrics.revisit_count += 1
                    tracer.add_event(
                        EventType.NODE_REVISITED,
                        node_id=v,
                        neighbor_id=u,
                        edge_id=edge_id,
                        depth=depth + 1,
                        frontier_size=len(queue)
                    )

            if goal_reached:
                break

        t_end = time.perf_counter()
        metrics.execution_time_ms = round((t_end - t_start) * 1000, 3)

        if not goal_reached:
            tracer.add_event(EventType.SEARCH_FAILED, node_id=source, frontier_size=0)
            metrics.solution_found = False
            return SearchResult(
                algorithm=self.name,
                source=source,
                destination=destination,
                cost_objective=objective.value,
                solution_found=False,
                metrics=metrics,
                events=tracer.get_events(),
                execution_status="NO_PATH_FOUND"
            )

        # Reconstruct path with precise parallel edge resolution
        node_path, edge_path, total_dist, total_time, total_cost = self._reconstruct_path(
            parent_map, source, destination, graph_engine, objective
        )

        metrics.solution_found = True
        metrics.path_length_meters = total_dist
        metrics.path_travel_time_seconds = total_time
        metrics.objective_cost = total_cost

        return SearchResult(
            algorithm=self.name,
            source=source,
            destination=destination,
            cost_objective=objective.value,
            solution_found=True,
            node_path=node_path,
            edge_path=edge_path,
            total_distance_meters=total_dist,
            total_travel_time_seconds=total_time,
            total_objective_cost=total_cost,
            metrics=metrics,
            events=tracer.get_events(),
            execution_status="SUCCESS"
        )

 