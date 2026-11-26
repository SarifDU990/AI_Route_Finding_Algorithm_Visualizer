from typing import Dict, Tuple, Set, List, Optional, Any
import time

from app.core.cost_model import CostObjective
from app.algorithms.base import BaseSearchAlgorithm, SearchResult
from app.algorithms.metrics import SearchMetrics
from app.algorithms.events import EventTracer, EventType

class IterativeDeepeningSearch(BaseSearchAlgorithm):
    """
    Iterative Deepening Search (IDS / IDDFS).
    Repeatedly applies Depth-Limited Search (DLS) with incrementally increasing depth bounds (0, 1, 2, ...).
    Combines the linear memory efficiency of DFS with the completeness and hop-optimality of BFS.
    """
    def __init__(self):
        super().__init__(name="Iterative Deepening Search (IDS)")

    def run(
        self,
        graph_engine: Any,
        source: int,
        destination: int,
        objective: CostObjective = CostObjective.DISTANCE,
        max_depth: int = 100,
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
            optimality_guarantee="OPTIMAL_HOPS_ONLY"
        )

        tracer.add_event(EventType.START, node_id=source, depth=0, frontier_size=1)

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

        all_unique_nodes: Set[int] = {source}
        parent_map: Dict[int, Tuple[int, str]] = {}
        goal_found = False

        # Iterative deepening loop over depth limits
        for limit in range(max_depth + 1):
            tracer.add_event(
                EventType.DEPTH_ITERATION_START,
                node_id=source,
                depth=limit,
                frontier_size=1
            )

            # DLS state for this iteration
            # Stack holds: (node_id, depth, path_set)
            # path_set tracks ancestors on the current search path to prevent directed cycles
            stack: List[Tuple[int, int, Set[int]]] = [(source, 0, {source})]
            # Map tracking the minimum depth at which a node was reached in this iteration
            iteration_best_depth: Dict[int, int] = {source: 0}
            any_cutoff = False

            while stack:
                metrics.max_frontier_size = max(metrics.max_frontier_size, len(stack))
                u, depth, path_set = stack.pop()
                metrics.nodes_expanded += 1

                tracer.add_event(
                    EventType.NODE_EXPANDED,
                    node_id=u,
                    depth=depth,
                    frontier_size=len(stack)
                )

                if u == destination:
                    goal_found = True
                    tracer.add_event(
                        EventType.GOAL_FOUND,
                        node_id=u,
                        depth=depth,
                        frontier_size=len(stack)
                    )
                    break

                if depth >= limit:
                    any_cutoff = True
                    continue

                outgoing_edges = graph_engine.get_neighbors(u, objective=objective)
                # Deterministic sorting (reversed for LIFO stack popping)
                outgoing_edges.sort(key=lambda e: (e["target_node_id"], e["edge_id"]), reverse=True)

                for edge in outgoing_edges:
                    metrics.edges_examined += 1
                    metrics.nodes_generated += 1

                    if edge.get("is_blocked", False) or edge.get("cost", 0.0) == float("inf"):
                        continue

                    v = edge["target_node_id"]
                    edge_id = edge["edge_id"]

                    # Path cycle check: do not visit a node already on current branch
                    if v in path_set:
                        continue

                    new_depth = depth + 1

                    # Prune if reached at an equal or shallower depth in this iteration
                    if v in iteration_best_depth and iteration_best_depth[v] <= new_depth:
                        metrics.revisit_count += 1
                        continue

                    iteration_best_depth[v] = new_depth
                    all_unique_nodes.add(v)
                    metrics.nodes_discovered += 1
                    parent_map[v] = (u, edge_id)

                    tracer.add_event(
                        EventType.NODE_DISCOVERED,
                        node_id=v,
                        neighbor_id=u,
                        edge_id=edge_id,
                        depth=new_depth,
                        frontier_size=len(stack) + 1
                    )

                    new_path = path_set.copy()
                    new_path.add(v)
                    stack.append((v, new_depth, new_path))

            if goal_found:
                break

            # If no node was pruned by the depth limit, entire connected component is exhausted
            if not any_cutoff:
                metrics.completeness_status = "EXHAUSTED"
                break

        t_end = time.perf_counter()
        metrics.execution_time_ms = round((t_end - t_start) * 1000, 3)
        metrics.unique_nodes_visited = len(all_unique_nodes)

        if not goal_found:
            tracer.add_event(EventType.SEARCH_FAILED, node_id=source, frontier_size=0)
            metrics.solution_found = False
            status = "DEPTH_LIMITED_CUTOFF" if limit == max_depth else "NO_PATH_FOUND"
            return SearchResult(
                algorithm=self.name,
                source=source,
                destination=destination,
                cost_objective=objective.value,
                solution_found=False,
                metrics=metrics,
                events=tracer.get_events(),
                execution_status=status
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

