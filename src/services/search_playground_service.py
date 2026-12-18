"""Search playground service for running and comparing Phase 2 algorithms."""

from __future__ import annotations

import math
import time
from collections.abc import Mapping
from typing import Any

from src.agent.extraction import DEFAULT_SAMPLE_GRAPH, parse_inline_graph
from src.algorithms.search import (
    DStarLite,
    astar_search,
    bfs_search,
    dfs_search,
    dstar_lite_search,
    ids_search,
    validate_search_result,
)

PLAYGROUND_PRESETS: dict[str, dict[str, dict[str, float]]] = {
    "Campus Weighted Graph": DEFAULT_SAMPLE_GRAPH,
    "Cyclic Weighted Graph": {
        "S": {"A": 2.0, "B": 6.0},
        "A": {"S": 2.0, "B": 1.0, "C": 7.0},
        "B": {"A": 1.0, "D": 3.0, "S": 6.0},
        "C": {"D": 1.0, "G": 4.0},
        "D": {"B": 3.0, "C": 1.0, "G": 10.0},
        "G": {"C": 4.0, "D": 10.0},
    },
    "Unreachable Goal Graph": {
        "Start": {"Mid1": 1.0, "Mid2": 3.0},
        "Mid1": {"Start": 1.0, "Mid2": 1.0},
        "Mid2": {"Mid1": 1.0},
        "Island": {"Goal": 2.0},
        "Goal": {"Island": 2.0},
    },
}

SEARCH_ALGORITHMS = {
    "A* (Weighted Optimal)": astar_search,
    "BFS (Fewest Hops)": bfs_search,
    "DFS (Depth-First)": dfs_search,
    "IDS (Iterative Deepening)": ids_search,
    "D* Lite (Incremental Shortest Path)": dstar_lite_search,
}


def parse_custom_graph_or_default(raw_edges: str) -> dict[str, dict[str, float]] | None:
    """Safely parse custom edge syntax like ``A->B:2, B->C:3`` without eval()."""
    return parse_inline_graph(raw_edges)


def run_playground_search(
    graph: Mapping[str, Mapping[str, float]],
    algorithm_label: str,
    start: str,
    goal: str,
) -> dict[str, Any]:
    """Execute the selected search algorithm and validate its output."""
    search_fn = SEARCH_ALGORITHMS[algorithm_label]
    t0 = time.perf_counter()
    result = search_fn(graph, start, goal)
    timing_ms = round((time.perf_counter() - t0) * 1000, 3)
    validated, validation_message = validate_search_result(graph, start, goal, result)
    return {
        "algorithm": algorithm_label,
        "result": result,
        "validated": validated,
        "validation_message": validation_message,
        "timing_ms": timing_ms,
    }


def run_dstar_replan_comparison(
    graph: Mapping[str, Mapping[str, float]],
    start: str,
    goal: str,
    edge_u: str,
    edge_v: str,
    new_cost: float | None,
) -> dict[str, Any]:
    """Compare D* Lite incremental replanning against a fresh A* run after an edge change."""
    planner = DStarLite(graph, start, goal)
    initial = planner.compute_shortest_path()

    t_dstar = time.perf_counter()
    planner.update_edge_cost(edge_u, edge_v, math.inf if new_cost is None else new_cost)
    replanned = planner.replan()
    dstar_ms = round((time.perf_counter() - t_dstar) * 1000, 3)

    updated_graph = planner.current_graph()
    t_astar = time.perf_counter()
    fresh_astar = astar_search(updated_graph, start, goal)
    astar_ms = round((time.perf_counter() - t_astar) * 1000, 3)

    dstar_ok, dstar_msg = validate_search_result(updated_graph, start, goal, replanned)
    astar_ok, astar_msg = validate_search_result(updated_graph, start, goal, fresh_astar)

    costs_match = (
        replanned["cost"] is None and fresh_astar["cost"] is None
    ) or (
        replanned["cost"] is not None
        and fresh_astar["cost"] is not None
        and math.isclose(float(replanned["cost"]), float(fresh_astar["cost"]), rel_tol=1e-9, abs_tol=1e-9)
    )

    return {
        "updated_graph": updated_graph,
        "initial": initial,
        "dstar_replanned": replanned,
        "dstar_validated": dstar_ok,
        "dstar_validation_msg": dstar_msg,
        "dstar_timing_ms": dstar_ms,
        "fresh_astar": fresh_astar,
        "astar_validated": astar_ok,
        "astar_validation_msg": astar_msg,
        "astar_timing_ms": astar_ms,
        "costs_match": costs_match,
    }
