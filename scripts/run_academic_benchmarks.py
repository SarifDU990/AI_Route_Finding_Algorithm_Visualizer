#!/usr/bin/env python3
"""
scripts/run_academic_benchmarks.py
Academic Benchmark Suite for CSE 4101/4111 AI Lab Project.
Evaluates all 6 search algorithms under standardized, deterministic configurations.
"""

import sys
import os
import json
import time
from pathlib import Path
from typing import Dict, Any, List

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = WORKSPACE_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.graph_engine import graph_engine
from app.core.cost_model import CostObjective
from app.scenarios.scenario_manager import ScenarioManager, TrafficLevel
from app.algorithms import (
    BreadthFirstSearch,
    DepthFirstSearch,
    UniformCostSearch,
    IterativeDeepeningSearch,
    AStarSearch,
    WeightedAStarSearch
)

BENCHMARK_PAIRS = [
    {
        "pair_id": "PAIR_1_SATMASJID_TO_LAKE",
        "description": "Cross-Dhanmondi (Satmasjid Rd to Lake / Rd 8A)",
        "source": 12633560757,
        "destination": 4957614023
    },
    {
        "pair_id": "PAIR_2_NORTH_TO_SOUTH",
        "description": "North Dhanmondi (Asad Gate area) to South (Science Lab area)",
        "source": 1787155368,
        "destination": 9974487404
    }
]

def run_benchmarks() -> Dict[str, Any]:
    print("=" * 80)
    print("STARTING ACADEMIC REPRODUCIBILITY BENCHMARK SUITE")
    print("CSE 4101 / 4111 Artificial Intelligence & AI Lab")
    print("Study Area: Dhanmondi Road Network (OpenStreetMap MultiDiGraph)")
    print("=" * 80)

    if not graph_engine.is_ready:
        graph_engine.initialize()

    scenario_mgr = ScenarioManager.get_instance()
    results = []

    # Algorithms to test
    algorithms = [
        ("BFS", BreadthFirstSearch(), {}),
        ("DFS", DepthFirstSearch(), {}),
        ("UCS", UniformCostSearch(), {}),
        ("IDS", IterativeDeepeningSearch(), {"max_depth": 35}),
        ("ASTAR", AStarSearch(), {}),
        ("WEIGHTED_ASTAR_1.5", WeightedAStarSearch(), {"weight": 1.5}),
        ("WEIGHTED_ASTAR_2.0", WeightedAStarSearch(), {"weight": 2.0})
    ]

    objectives = [
        CostObjective.DISTANCE,
        CostObjective.TIME,
        CostObjective.GENERALIZED
    ]

    # 1. Baseline Evaluation (Scenario Version 0)
    scenario_mgr.reset()
    baseline_version = scenario_mgr.version

    for pair in BENCHMARK_PAIRS:
        src = pair["source"]
        dst = pair["destination"]
        pair_id = pair["pair_id"]

        for obj in objectives:
            for algo_name, algo_instance, extra_kwargs in algorithms:
                t0 = time.perf_counter()
                res = algo_instance.run(
                    graph_engine=graph_engine,
                    source=src,
                    destination=dst,
                    objective=obj,
                    **extra_kwargs
                )
                dt_ms = round((time.perf_counter() - t0) * 1000, 3)

                record = {
                    "pair_id": pair_id,
                    "source_node": src,
                    "destination_node": dst,
                    "objective": obj.value,
                    "scenario_id": scenario_mgr.active_preset or "BASELINE",
                    "scenario_version": baseline_version,
                    "algorithm": algo_name,
                    "parameters": extra_kwargs,
                    "solution_found": res.solution_found,
                    "hops_count": len(res.node_path) - 1 if len(res.node_path) > 1 else 0,
                    "path_distance_m": round(res.total_distance_meters, 2),
                    "travel_time_s": round(res.total_travel_time_seconds, 2),
                    "objective_cost": round(res.total_objective_cost, 4),
                    "nodes_expanded": res.metrics.nodes_expanded,
                    "nodes_generated": res.metrics.nodes_generated,
                    "max_frontier_size": res.metrics.max_frontier_size,
                    "execution_time_ms": res.metrics.execution_time_ms,
                    "measured_wall_time_ms": dt_ms,
                    "optimality_guarantee": res.metrics.optimality_guarantee,
                    "optimality_bound_factor": res.metrics.optimality_bound_factor
                }
                results.append(record)
                print(f"[{algo_name:<19}] {pair_id} | Obj: {obj.value:<12} | Cost: {record['objective_cost']:>9.2f} | Expanded: {record['nodes_expanded']:>4} | Time: {record['execution_time_ms']:>6.2f}ms")

    # 2. Closure Scenario Evaluation (Scenario Version > 0)
    # Block a segment along the optimal path for Pair 1
    scenario_mgr.reset()
    # Find baseline A* path on Distance
    astar = AStarSearch()
    base_astar_res = astar.run(graph_engine, BENCHMARK_PAIRS[0]["source"], BENCHMARK_PAIRS[0]["destination"], CostObjective.DISTANCE)
    blocked_edge = base_astar_res.edge_path[len(base_astar_res.edge_path) // 2]
    
    scenario_mgr.apply_closure([blocked_edge], is_blocked=True, both_directions=True)
    closure_version = scenario_mgr.version

    print("\n--- EVALUATING DYNAMIC REPLANNING UNDER ROAD CLOSURE (Scenario v" + str(closure_version) + ") ---")
    for algo_name, algo_instance, extra_kwargs in algorithms:
        res = algo_instance.run(
            graph_engine=graph_engine,
            source=BENCHMARK_PAIRS[0]["source"],
            destination=BENCHMARK_PAIRS[0]["destination"],
            objective=CostObjective.DISTANCE,
            **extra_kwargs
        )
        record = {
            "pair_id": BENCHMARK_PAIRS[0]["pair_id"],
            "source_node": BENCHMARK_PAIRS[0]["source"],
            "destination_node": BENCHMARK_PAIRS[0]["destination"],
            "objective": CostObjective.DISTANCE.value,
            "scenario_id": f"CLOSURE_EDGE_{blocked_edge}",
            "scenario_version": closure_version,
            "algorithm": algo_name,
            "parameters": extra_kwargs,
            "solution_found": res.solution_found,
            "hops_count": len(res.node_path) - 1 if len(res.node_path) > 1 else 0,
            "path_distance_m": round(res.total_distance_meters, 2),
            "travel_time_s": round(res.total_travel_time_seconds, 2),
            "objective_cost": round(res.total_objective_cost, 4),
            "nodes_expanded": res.metrics.nodes_expanded,
            "nodes_generated": res.metrics.nodes_generated,
            "max_frontier_size": res.metrics.max_frontier_size,
            "execution_time_ms": res.metrics.execution_time_ms,
            "optimality_guarantee": res.metrics.optimality_guarantee,
            "optimality_bound_factor": res.metrics.optimality_bound_factor
        }
        results.append(record)
        # Verify blocked edge is not in replanned route
        assert blocked_edge not in res.edge_path, f"Blocked edge {blocked_edge} appeared in {algo_name} replanned route!"
        print(f"[REPLAN {algo_name:<12}] Cost: {record['objective_cost']:>9.2f}m | Expanded: {record['nodes_expanded']:>4} | Avoided Blocked: True")

    # Reset scenario to clean state
    scenario_mgr.reset()

    # Save to JSON
    out_dir = WORKSPACE_ROOT / "docs" / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "academic_benchmarks.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump({
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "graph": "dhanmondi.graphml",
            "nodes_count": len(graph_engine.nodes_dict),
            "edges_count": len(graph_engine.edges_dict),
            "benchmark_results": results
        }, f, indent=2)

    print(f"\nSaved {len(results)} benchmark records to {out_file}")
    return {"results": results, "count": len(results)}

if __name__ == "__main__":
    run_benchmarks()
