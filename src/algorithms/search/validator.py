"""Independent validator for search algorithm results."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any


def _is_reachable(
    graph: Mapping[str, Mapping[str, float]],
    start: str,
    goal: str,
) -> bool:
    """Independent DFS reachability check to verify 'no path' claims."""
    if start not in graph or goal not in graph:
        return False
    stack = [start]
    seen: set[str] = {start}
    while stack:
        node = stack.pop()
        if node == goal:
            return True
        for neighbour in graph.get(node, {}):
            if neighbour not in seen:
                seen.add(neighbour)
                stack.append(neighbour)
    return False


def validate_search_result(
    graph: Mapping[str, Mapping[str, float]],
    start: str,
    goal: str,
    result: Mapping[str, Any],
) -> tuple[bool, str]:
    """Independently verify that a search output satisfies structural and cost invariants.

    Checks performed:
        1. Output contains ``path``, ``cost``, and non-negative integer ``expanded``.
        2. If ``path`` is ``None``, ``cost`` must be ``None`` and an independent
           reachability traversal must confirm ``goal`` is unreachable from ``start``.
        3. Otherwise, ``path`` starts at ``start``, ends at ``goal``, uses only
           valid edges present in ``graph``, and its summed edge weights match
           ``cost`` within floating-point tolerance.
    """
    required_keys = {"path", "cost", "expanded"}
    if not required_keys.issubset(result.keys()):
        missing = sorted(required_keys - set(result.keys()))
        return False, f"Missing required result keys: {missing}"

    expanded = result["expanded"]
    if isinstance(expanded, bool) or not isinstance(expanded, int) or expanded < 0:
        return False, f"Invalid expanded count: {expanded!r}"

    path = result["path"]
    cost = result["cost"]

    if path is None:
        if cost is not None:
            return False, f"Expected cost=None when path=None, got {cost!r}"
        if _is_reachable(graph, start, goal):
            return False, f"Reported no path, but {goal!r} is reachable from {start!r}"
        return True, "Confirmed unreachable goal"

    if not isinstance(path, list) or not path:
        return False, "Path must be a non-empty list or None"

    if start not in graph or goal not in graph:
        return False, "Start or goal node is not present in graph"

    if path[0] != start or path[-1] != goal:
        return False, f"Path endpoints {path[0]!r}->{path[-1]!r} do not match {start!r}->{goal!r}"

    if cost is None or isinstance(cost, bool) or not isinstance(cost, (int, float)):
        return False, f"Invalid cost value: {cost!r}"

    computed_cost = 0.0
    for u, v in zip(path, path[1:]):
        if u not in graph or v not in graph[u]:
            return False, f"Invalid edge in path: ({u!r}, {v!r})"
        computed_cost += float(graph[u][v])

    if not math.isclose(computed_cost, float(cost), rel_tol=1e-9, abs_tol=1e-9):
        return False, f"Cost mismatch: reported {cost}, actual edge sum {computed_cost}"

    return True, f"Valid path of {len(path) - 1} edge(s) with total cost {computed_cost:g}"
