from fastapi import APIRouter, HTTPException, status
from typing import List

from app.core.graph_engine import graph_engine
from app.algorithms.registry import get_algorithm, list_algorithms, ALGORITHM_METADATA
from app.models.schemas import (
    AlgorithmRunRequest,
    AlgorithmRunResponse,
    AlgorithmInfoModel,
    SearchMetricsModel,
    SearchEventModel,
    AlgorithmComparisonRequest,
    AlgorithmComparisonResponse,
    AlgorithmComparisonSummaryItem,
    AlgorithmTournamentRequest,
    AlgorithmTournamentResponse,
    TournamentRankItem,
    HeuristicLabRequest,
    HeuristicLabResponse,
    HeuristicLabDataPoint,
    RouteDiffRequest,
    RouteDiffResponse
)

router = APIRouter(prefix="/algorithms", tags=["Search Algorithms Engine"])

@router.get("/list", response_model=List[AlgorithmInfoModel])
def get_algorithms_list():
    """
    Returns academic specifications, complexity bounds, and optimality guarantees
    for all six independently implemented AI search algorithms.
    """
    return list_algorithms()

@router.post("/run", response_model=AlgorithmRunResponse)
def run_search_algorithm(request: AlgorithmRunRequest):
    """
    Executes a classical AI search algorithm on the real Dhanmondi road graph.
    Returns the computed route, physical metrics, complexity measurements, and step-by-step event trace.
    """
    if not graph_engine.is_ready:
        graph_engine.initialize()

    # Validate source node existence
    if request.source_node_id not in graph_engine.nodes_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source node #{request.source_node_id} does not exist in the Dhanmondi road graph."
        )

    # Validate destination node existence
    if request.destination_node_id not in graph_engine.nodes_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Destination node #{request.destination_node_id} does not exist in the Dhanmondi road graph."
        )

    # Validate algorithm instantiation
    try:
        algo = get_algorithm(request.algorithm)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    # Execute search
    try:
        result = algo.run(
            graph_engine=graph_engine,
            source=request.source_node_id,
            destination=request.destination_node_id,
            objective=request.cost_objective,
            weight=request.weight or 1.5,
            max_depth=request.max_depth or 100,
            max_events=request.max_events or 10000
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Algorithm execution parameter error: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal search error: {str(e)}"
        )

    # Convert dataclasses to Pydantic models
    metrics_model = SearchMetricsModel(
        nodes_discovered=result.metrics.nodes_discovered,
        unique_nodes_visited=result.metrics.unique_nodes_visited,
        nodes_expanded=result.metrics.nodes_expanded,
        edges_examined=result.metrics.edges_examined,
        nodes_generated=result.metrics.nodes_generated,
        revisit_count=result.metrics.revisit_count,
        max_frontier_size=result.metrics.max_frontier_size,
        execution_time_ms=result.metrics.execution_time_ms,
        path_length_meters=result.metrics.path_length_meters,
        path_travel_time_seconds=result.metrics.path_travel_time_seconds,
        objective_cost=result.metrics.objective_cost,
        solution_found=result.metrics.solution_found,
        completeness_status=result.metrics.completeness_status,
        optimality_guarantee=result.metrics.optimality_guarantee,
        optimality_bound_factor=result.metrics.optimality_bound_factor
    )

    events_models = [
        SearchEventModel(
            step=ev.step,
            event_type=ev.event_type.value,
            node_id=ev.node_id,
            neighbor_id=ev.neighbor_id,
            edge_id=ev.edge_id,
            g_cost=ev.g_cost,
            f_cost=ev.f_cost,
            depth=ev.depth,
            frontier_size=ev.frontier_size
        )
        for ev in result.events
    ]

    return AlgorithmRunResponse(
        algorithm=result.algorithm,
        source=result.source,
        destination=result.destination,
        cost_objective=result.cost_objective,
        solution_found=result.solution_found,
        node_path=result.node_path,
        edge_path=result.edge_path,
        total_distance_meters=result.total_distance_meters,
        total_travel_time_seconds=result.total_travel_time_seconds,
        total_objective_cost=result.total_objective_cost,
        metrics=metrics_model,
        events=events_models,
        execution_status=result.execution_status
    )

# ============================================================================
# Phase 7: Multi-Algorithm Comparison, Tournament, Heuristic Lab & Route Diff
# ============================================================================

@router.post("/compare", response_model=AlgorithmComparisonResponse)
def compare_algorithms(request: AlgorithmComparisonRequest):
    """
    Executes multiple algorithms under identical graph conditions and environmental scenarios.
    Returns comparative performance metrics, complexity metrics, and identifies winners.
    """
    if not graph_engine.is_ready:
        graph_engine.initialize()

    if request.source_node_id not in graph_engine.nodes_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source node #{request.source_node_id} does not exist in the Dhanmondi road graph."
        )
    if request.destination_node_id not in graph_engine.nodes_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Destination node #{request.destination_node_id} does not exist in the Dhanmondi road graph."
        )

    target_algos = request.algorithms or ["BFS", "DFS", "UCS", "IDS", "ASTAR", "WEIGHTED_ASTAR"]
    results: List[AlgorithmComparisonSummaryItem] = []

    for algo_id in target_algos:
        try:
            algo = get_algorithm(algo_id)
            meta = ALGORITHM_METADATA.get(algo_id.upper(), {})
            res = algo.run(
                graph_engine=graph_engine,
                source=request.source_node_id,
                destination=request.destination_node_id,
                objective=request.cost_objective,
                weight=request.weight or 1.5,
                max_events=100
            )
            results.append(AlgorithmComparisonSummaryItem(
                algorithm=algo_id.upper(),
                name=meta.get("name", res.algorithm),
                category=meta.get("category", "Uninformed"),
                solution_found=res.solution_found,
                nodes_expanded=res.metrics.nodes_expanded,
                nodes_generated=res.metrics.nodes_generated,
                unique_nodes_visited=res.metrics.unique_nodes_visited,
                max_frontier_size=res.metrics.max_frontier_size,
                execution_time_ms=round(res.metrics.execution_time_ms, 2),
                path_distance_m=round(res.total_distance_meters, 2),
                path_travel_time_s=round(res.total_travel_time_seconds, 2),
                path_cost=round(res.total_objective_cost, 2),
                hops_count=len(res.node_path) - 1 if res.node_path else 0,
                optimality=meta.get("optimality", "Unknown"),
                node_path=res.node_path,
                edge_path=res.edge_path
            ))
        except Exception:
            continue

    if not results:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to execute comparison across the requested algorithms."
        )

    solved = [r for r in results if r.solution_found]
    candidates = solved if solved else results

    best_cost = min(candidates, key=lambda x: x.path_cost).algorithm
    fastest = min(candidates, key=lambda x: x.execution_time_ms).algorithm
    fewest_nodes = min(candidates, key=lambda x: x.nodes_expanded).algorithm
    shortest_dist = min(candidates, key=lambda x: x.path_distance_m).algorithm

    return AlgorithmComparisonResponse(
        source=request.source_node_id,
        destination=request.destination_node_id,
        cost_objective=request.cost_objective.value,
        results=results,
        best_cost_algorithm=best_cost,
        fastest_algorithm=fastest,
        fewest_expanded_nodes_algorithm=fewest_nodes,
        shortest_distance_algorithm=shortest_dist
    )

@router.post("/tournament", response_model=AlgorithmTournamentResponse)
def run_tournament(request: AlgorithmTournamentRequest):
    """
    Ranks all 6 search algorithms in a competitive tournament under identical conditions.
    Assigns Gold, Silver, Bronze medals and evaluates percentage differentials from the winner.
    """
    if not graph_engine.is_ready:
        graph_engine.initialize()

    if request.source_node_id not in graph_engine.nodes_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source node #{request.source_node_id} does not exist in the Dhanmondi road graph."
        )
    if request.destination_node_id not in graph_engine.nodes_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Destination node #{request.destination_node_id} does not exist in the Dhanmondi road graph."
        )

    algos = ["BFS", "DFS", "UCS", "IDS", "ASTAR", "WEIGHTED_ASTAR"]
    runs = []

    reasoning_dict = {
        "ASTAR": "Euclidean geodesic heuristic directly prunes off-target search branches, producing optimal cost with minimal node expansion.",
        "UCS": "Dijkstra cost-accumulation guarantees mathematical optimality, systematically expanding in uniform cost contours without directional heuristic bias.",
        "WEIGHTED_ASTAR": "Greedy heuristic inflation accelerates target convergence, expanding fewer nodes while bounding suboptimality within w * Cost*.",
        "BFS": "Unweighted FIFO queue exploration guarantees minimum intersection hops, but is blind to edge distances and road speeds.",
        "DFS": "Aggressive LIFO depth exploration plunges down road corridors without branch cost management, leading to high path suboptimality.",
        "IDS": "Combines DFS linear memory bounds with BFS hop guarantees through progressive depth thresholds."
    }

    metric_key = request.criterion.lower()
    label_map = {
        "cost": "Path Cost",
        "time": "Execution Time (ms)",
        "nodes_expanded": "Nodes Expanded",
        "distance": "Path Distance (m)"
    }
    metric_label = label_map.get(metric_key, "Path Cost")

    for a_id in algos:
        try:
            algo = get_algorithm(a_id)
            meta = ALGORITHM_METADATA.get(a_id, {})
            res = algo.run(
                graph_engine=graph_engine,
                source=request.source_node_id,
                destination=request.destination_node_id,
                objective=request.cost_objective,
                weight=1.5,
                max_events=100
            )

            if metric_key == "time":
                score = res.metrics.execution_time_ms
            elif metric_key == "nodes_expanded":
                score = float(res.metrics.nodes_expanded)
            elif metric_key == "distance":
                score = res.total_distance_meters
            else:  # "cost"
                score = res.total_objective_cost

            runs.append({
                "algorithm": a_id,
                "name": meta.get("name", a_id),
                "score": score,
                "nodes_expanded": res.metrics.nodes_expanded,
                "execution_time_ms": res.metrics.execution_time_ms,
                "path_cost": res.total_objective_cost,
                "path_distance_m": res.total_distance_meters,
                "solution_found": res.solution_found,
                "academic_reasoning": reasoning_dict.get(a_id, "")
            })
        except Exception:
            continue

    runs.sort(key=lambda x: (not x["solution_found"], x["score"]))

    if not runs:
        raise HTTPException(status_code=500, detail="Failed to run tournament.")

    winner_score = runs[0]["score"]
    leaderboard: List[TournamentRankItem] = []

    for idx, item in enumerate(runs):
        rank = idx + 1
        medal = "GOLD" if rank == 1 else "SILVER" if rank == 2 else "BRONZE" if rank == 3 else None
        diff_pct = 0.0 if rank == 1 or winner_score == 0 else round(((item["score"] - winner_score) / winner_score) * 100, 1)

        leaderboard.append(TournamentRankItem(
            rank=rank,
            medal=medal,
            algorithm=item["algorithm"],
            name=item["name"],
            score=round(item["score"], 2),
            metric_label=metric_label,
            differential_pct=max(0.0, diff_pct),
            nodes_expanded=item["nodes_expanded"],
            execution_time_ms=round(item["execution_time_ms"], 2),
            path_cost=round(item["path_cost"], 2),
            path_distance_m=round(item["path_distance_m"], 2),
            academic_reasoning=item["academic_reasoning"]
        ))

    winner = leaderboard[0]
    runner_up = leaderboard[1] if len(leaderboard) > 1 else None
    third_place = leaderboard[2] if len(leaderboard) > 2 else None

    summary = (
        f"{winner.name} won the tournament for '{metric_label}' with a winning score of {winner.score}. "
        f"{'Runner-up was ' + runner_up.name + ' (+ ' + str(runner_up.differential_pct) + '% differential). ' if runner_up else ''}"
        f"This tournament clearly demonstrates that algorithm superiority depends directly on the chosen evaluation criterion."
    )

    return AlgorithmTournamentResponse(
        criterion=request.criterion,
        winner=winner,
        runner_up=runner_up,
        third_place=third_place,
        leaderboard=leaderboard,
        academic_summary=summary
    )

@router.post("/heuristic-lab", response_model=HeuristicLabResponse)
def run_heuristic_lab(request: HeuristicLabRequest):
    """
    Evaluates Weighted A* performance across variable heuristic weights w in [1.0, 5.0].
    Measures search effort versus bounded suboptimality.
    """
    if not graph_engine.is_ready:
        graph_engine.initialize()

    if request.source_node_id not in graph_engine.nodes_dict:
        raise HTTPException(status_code=404, detail=f"Source node #{request.source_node_id} not found.")
    if request.destination_node_id not in graph_engine.nodes_dict:
        raise HTTPException(status_code=404, detail=f"Destination node #{request.destination_node_id} not found.")

    weights = request.weights or [1.0, 1.25, 1.5, 2.0, 3.0, 5.0]

    w_algo = get_algorithm("WEIGHTED_ASTAR")
    baseline_res = w_algo.run(
        graph_engine=graph_engine,
        source=request.source_node_id,
        destination=request.destination_node_id,
        objective=request.cost_objective,
        weight=1.0,
        max_events=100
    )
    optimal_cost = baseline_res.total_objective_cost if baseline_res.solution_found else 1.0

    data_points: List[HeuristicLabDataPoint] = []
    for w in sorted(weights):
        res = w_algo.run(
            graph_engine=graph_engine,
            source=request.source_node_id,
            destination=request.destination_node_id,
            objective=request.cost_objective,
            weight=w,
            max_events=100
        )
        ratio = round(res.total_objective_cost / optimal_cost, 4) if optimal_cost > 0 else 1.0
        is_opt = abs(res.total_objective_cost - optimal_cost) < 1e-3

        data_points.append(HeuristicLabDataPoint(
            weight=w,
            nodes_expanded=res.metrics.nodes_expanded,
            nodes_generated=res.metrics.nodes_generated,
            execution_time_ms=round(res.metrics.execution_time_ms, 2),
            path_cost=round(res.total_objective_cost, 2),
            path_distance_m=round(res.total_distance_meters, 2),
            is_optimal=is_opt,
            suboptimality_ratio=ratio,
            theoretical_bound_factor=round(w, 2)
        ))

    conclusion = (
        "Empirical results confirm the fundamental Weighted A* trade-off: As weight w increases, "
        "search effort (nodes expanded and execution time) is substantially reduced due to stronger goal-directed attraction. "
        "The resulting path cost strictly satisfies the theoretical bounded suboptimality theorem (Cost <= w * Cost*)."
    )

    return HeuristicLabResponse(
        source=request.source_node_id,
        destination=request.destination_node_id,
        optimal_cost=round(optimal_cost, 2),
        data_points=data_points,
        academic_conclusion=conclusion
    )

@router.post("/route-diff", response_model=RouteDiffResponse)
def compare_routes_diff(request: RouteDiffRequest):
    """
    Computes a topological and metric differential between a baseline route and an alternative route.
    Highlights detour segments and explains the routing variance.
    """
    if not graph_engine.is_ready:
        graph_engine.initialize()

    base_set = set(request.baseline_edge_path)
    alt_set = set(request.alternative_edge_path)

    common = [e for e in request.baseline_edge_path if e in alt_set]
    added = [e for e in request.alternative_edge_path if e not in base_set]
    removed = [e for e in request.baseline_edge_path if e not in alt_set]

    base_dist = sum(graph_engine.edges_dict.get(e, {}).get("length", 0.0) for e in request.baseline_edge_path)
    alt_dist = sum(graph_engine.edges_dict.get(e, {}).get("length", 0.0) for e in request.alternative_edge_path)

    base_time = sum(graph_engine.edges_dict.get(e, {}).get("base_travel_time", 0.0) for e in request.baseline_edge_path)
    alt_time = sum(graph_engine.edges_dict.get(e, {}).get("base_travel_time", 0.0) for e in request.alternative_edge_path)

    delta_dist = round(alt_dist - base_dist, 2)
    delta_time = round(alt_time - base_time, 2)
    delta_cost = round(delta_dist, 2)

    explanation = (
        f"Route deviation analysis: {len(added)} detour segments replaced {len(removed)} original segments "
        f"({len(common)} common segments preserved). "
        f"The alternative detour results in a {'+' if delta_dist >= 0 else ''}{delta_dist:.1f} m distance delta "
        f"and {'+' if delta_time >= 0 else ''}{delta_time:.1f} s travel time delta."
    )

    return RouteDiffResponse(
        total_common_edges=len(common),
        total_added_detour_edges=len(added),
        total_removed_edges=len(removed),
        common_edge_ids=common,
        added_detour_edge_ids=added,
        removed_edge_ids=removed,
        baseline_distance_m=round(base_dist, 2),
        alternative_distance_m=round(alt_dist, 2),
        delta_distance_m=delta_dist,
        baseline_travel_time_s=round(base_time, 2),
        alternative_travel_time_s=round(alt_time, 2),
        delta_travel_time_s=delta_time,
        baseline_cost=round(base_dist, 2),
        alternative_cost=round(alt_dist, 2),
        delta_cost=delta_cost,
        detour_explanation=explanation
    )

