import heapq
from typing import Dict, Tuple, Set, List, Any
import time

from app.core.cost_model import CostObjective
from app.algorithms.base import BaseSearchAlgorithm, SearchResult
from app.algorithms.metrics import SearchMetrics
from app.algorithms.events import EventTracer, EventType
 
class UniformCostSearch(BaseSearchAlgorithm):
    """
    Uniform Cost Search (Dijkstra's Algorithm).
    Expands nodes in strictly increasing order of cumulative path cost g(n) using a min-heap.
    Guarantees cost-optimality for any non-negative edge costs (Distance, Time, Generalized).
    Goal test applied when goal node is POPPED from the priority queue.
    """
    def __init__(self):
        super().__init__(name="Uniform Cost Search (UCS)")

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

        invalid = self._validate_inputs(graph_engine, source, destination)
        if invalid:
            return invalid

        tracer = EventTracer(max_events=max_events)
        metrics = SearchMetrics(
            completeness_status="COMPLETE",
            optimality_guarantee="OPTIMAL"
        )

        tracer.add_event(EventType.START, node_id=source, g_cost=0.0, frontier_size=1)

        if source == destination:
            t_end = time.perf_counter()
            metrics.execution_time_ms = round((t_end - t_start) * 1000, 3)
            metrics.solution_found = True
            metrics.nodes_discovered = 1
            metrics.unique_nodes_visited = 1
            tracer.add_event(EventType.GOAL_FOUND, node_id=source, g_cost=0.0, frontier_size=0)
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

        # Priority Queue: (g_cost, tie_breaker_id, node_id)
        pq: List[Tuple[float, int, int]] = []
        entry_counter = 0

        heapq.heappush(pq, (0.0, entry_counter, source))
        entry_counter += 1

        best_cost: Dict[int, float] = {source: 0.0}
        settled: Set[int] = set()
        parent_map: Dict[int, Tuple[int, str]] = {}

        metrics.nodes_discovered = 1
        metrics.unique_nodes_visited = 1
        metrics.max_frontier_size = 1

        goal_reached = False

        while pq:
            metrics.max_frontier_size = max(metrics.max_frontier_size, len(pq))
            curr_g, _, u = heapq.heappop(pq)

            if u in settled:
                continue

            settled.add(u)
            metrics.nodes_expanded += 1

            tracer.add_event(
                EventType.NODE_EXPANDED,
                node_id=u,
                g_cost=curr_g,
                frontier_size=len(pq)
            )

            # Goal test on popping guarantees cost optimality
            if u == destination:
                goal_reached = True
                tracer.add_event(
                    EventType.GOAL_FOUND,
                    node_id=u,
                    g_cost=curr_g,
                    frontier_size=len(pq)
                )
                break

            outgoing_edges = graph_engine.get_neighbors(u, objective=objective)
            # Deterministic sorting: by cost, then target node ID, then edge ID
            outgoing_edges.sort(key=lambda e: (e["cost"], e["target_node_id"], e["edge_id"]))

            for edge in outgoing_edges:
                metrics.edges_examined += 1
                metrics.nodes_generated += 1

                edge_cost = edge.get("cost", float("inf"))
                if edge.get("is_blocked", False) or edge_cost == float("inf"):
                    continue

                v = edge["target_node_id"]
                edge_id = edge["edge_id"]
                tentative_g = curr_g + edge_cost

                if v in settled:
                    metrics.revisit_count += 1
                    continue

                if tentative_g < best_cost.get(v, float("inf")):
                    # Edge relaxation
                    is_new = v not in best_cost
                    best_cost[v] = tentative_g
                    parent_map[v] = (u, edge_id)

                    heapq.heappush(pq, (tentative_g, entry_counter, v))
                    entry_counter += 1

                    if is_new:
                        metrics.nodes_discovered += 1
                        metrics.unique_nodes_visited += 1
                        tracer.add_event(
                            EventType.NODE_DISCOVERED,
                            node_id=v,
                            neighbor_id=u,
                            edge_id=edge_id,
                            g_cost=tentative_g,
                            frontier_size=len(pq)
                        )
                    else:
                        tracer.add_event(
                            EventType.EDGE_RELAXED,
                            node_id=v,
                            neighbor_id=u,
                            edge_id=edge_id,
                            g_cost=tentative_g,
                            frontier_size=len(pq)
                        )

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

