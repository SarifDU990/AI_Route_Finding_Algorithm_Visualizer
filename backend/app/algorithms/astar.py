import heapq
from typing import Dict, Tuple, Set, List, Any
import time

from app.core.cost_model import CostObjective
from app.algorithms.base import BaseSearchAlgorithm, SearchResult
from app.algorithms.metrics import SearchMetrics
from app.algorithms.events import EventTracer, EventType
from app.algorithms.heuristics import HeuristicCalculator

class AStarSearch(BaseSearchAlgorithm):
    """
    A* Search Algorithm.
    Informed heuristic search that evaluates nodes via f(n) = g(n) + h(n).
    Guarantees cost-optimality when the heuristic h(n) is admissible (never overestimates).
    Uses Haversine geodesic lower bound for Distance, and maximum-speed traversal lower bound for Travel Time.
    """
    def __init__(self):
        super().__init__(name="A* Search")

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

        goal_node_data = graph_engine.get_node(destination)
        source_node_data = graph_engine.get_node(source)

        h_start = HeuristicCalculator.calculate(source_node_data, goal_node_data, objective)
        tracer.add_event(EventType.START, node_id=source, g_cost=0.0, f_cost=h_start, frontier_size=1)

        if source == destination:
            t_end = time.perf_counter()
            metrics.execution_time_ms = round((t_end - t_start) * 1000, 3)
            metrics.solution_found = True
            metrics.nodes_discovered = 1
            metrics.unique_nodes_visited = 1
            tracer.add_event(EventType.GOAL_FOUND, node_id=source, g_cost=0.0, f_cost=0.0, frontier_size=0)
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

        # Min-heap: (f_cost, h_cost, tie_breaker_id, node_id)
        # Secondary sort on lower h_cost prefers nodes closer to goal on equal f
        pq: List[Tuple[float, float, int, int]] = []
        entry_counter = 0

        heapq.heappush(pq, (h_start, h_start, entry_counter, source))
        entry_counter += 1

        g_score: Dict[int, float] = {source: 0.0}
        closed_set: Set[int] = set()
        parent_map: Dict[int, Tuple[int, str]] = {}

        metrics.nodes_discovered = 1
        metrics.unique_nodes_visited = 1
        metrics.max_frontier_size = 1

        goal_reached = False

        while pq:
            metrics.max_frontier_size = max(metrics.max_frontier_size, len(pq))
            curr_f, curr_h, _, u = heapq.heappop(pq)

            if u in closed_set:
                continue

            closed_set.add(u)
            metrics.nodes_expanded += 1
            curr_g = g_score[u]

            tracer.add_event(
                EventType.NODE_EXPANDED,
                node_id=u,
                g_cost=curr_g,
                f_cost=curr_f,
                frontier_size=len(pq)
            )

            # Goal test on popping guarantees optimality
            if u == destination:
                goal_reached = True
                tracer.add_event(
                    EventType.GOAL_FOUND,
                    node_id=u,
                    g_cost=curr_g,
                    f_cost=curr_f,
                    frontier_size=len(pq)
                )
                break

            outgoing_edges = graph_engine.get_neighbors(u, objective=objective)
            # Deterministic sorting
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

                if v in closed_set:
                    metrics.revisit_count += 1
                    continue

                if tentative_g < g_score.get(v, float("inf")):
                    is_new = v not in g_score
                    g_score[v] = tentative_g
                    parent_map[v] = (u, edge_id)

                    v_data = graph_engine.get_node(v)
                    h_v = HeuristicCalculator.calculate(v_data, goal_node_data, objective)
                    f_v = tentative_g + h_v

                    heapq.heappush(pq, (f_v, h_v, entry_counter, v))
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
                            f_cost=f_v,
                            frontier_size=len(pq)
                        )
                    else:
                        tracer.add_event(
                            EventType.EDGE_RELAXED,
                            node_id=v,
                            neighbor_id=u,
                            edge_id=edge_id,
                            g_cost=tentative_g,
                            f_cost=f_v,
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

