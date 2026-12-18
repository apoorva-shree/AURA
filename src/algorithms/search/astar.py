"""A* best-first search over non-negative weighted graphs."""

from __future__ import annotations

import heapq
import math
from collections.abc import Callable, Mapping
from typing import Any


def _zero_heuristic(_node: str, _goal: str) -> float:
    """Default zero heuristic (reduces A* safely to Dijkstra's algorithm)."""
    return 0.0


def _reconstruct_path(came_from: dict[str, str | None], goal: str) -> list[str]:
    """Walk predecessor pointers backward from goal to start."""
    path: list[str] = []
    node: str | None = goal
    while node is not None:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path


def astar_search(
    graph: Mapping[str, Mapping[str, float]],
    start: str,
    goal: str,
    heuristic: Callable[[str, str], float] | None = None,
) -> dict[str, Any]:
    """Find a lowest-cost path from start to goal using A* search.

    Inputs:
        graph: Adjacency mapping ``{node: {neighbour: cost}}`` with edge costs >= 0.
        start: Starting node identifier.
        goal: Target node identifier.
        heuristic: Optional function ``h(node, goal) -> float`` estimating
            remaining cost. Defaults to 0 (Dijkstra's algorithm).

    Assumptions:
        All edge costs are finite and non-negative. When ``heuristic`` is
        admissible (never overestimates true remaining cost) and consistent,
        the first time ``goal`` is popped from the priority queue gives an
        optimal-cost path.

    Complexity:
        Time: O((V + E) log V) in the worst case using a binary heap.
        Space: O(V) for g-scores, predecessor pointers, and the open heap.

    Limitations:
        Raises ``ValueError`` on negative edge weights. An inadmissible
        heuristic can trade optimality for speed and produce suboptimal paths.
    """
    if start not in graph or goal not in graph:
        return {"path": None, "cost": None, "expanded": 0}

    if start == goal:
        return {"path": [start], "cost": 0.0, "expanded": 0}

    h_fn = heuristic if heuristic is not None else _zero_heuristic

    g_scores: dict[str, float] = {start: 0.0}
    came_from: dict[str, str | None] = {start: None}
    open_heap: list[tuple[float, int, float, str]] = [(float(h_fn(start, goal)), 0, 0.0, start)]
    tie_counter = 1
    expanded = 0

    while open_heap:
        _f, _tie, current_g, current = heapq.heappop(open_heap)

        if current_g > g_scores.get(current, math.inf):
            continue

        if current == goal:
            path = _reconstruct_path(came_from, goal)
            return {"path": path, "cost": float(current_g), "expanded": expanded}

        expanded += 1

        for neighbour, raw_weight in graph.get(current, {}).items():
            weight = float(raw_weight)
            if weight < 0:
                raise ValueError(f"Negative edge weight {weight} on edge ({current}, {neighbour})")

            tentative_g = current_g + weight
            if tentative_g < g_scores.get(neighbour, math.inf):
                g_scores[neighbour] = tentative_g
                came_from[neighbour] = current
                f_score = tentative_g + float(h_fn(neighbour, goal))
                heapq.heappush(open_heap, (f_score, tie_counter, tentative_g, neighbour))
                tie_counter += 1

    return {"path": None, "cost": None, "expanded": expanded}
