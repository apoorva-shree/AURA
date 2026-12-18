"""Iterative Deepening Search (IDS) over adjacency-dict graphs."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def _compute_path_cost(
    graph: Mapping[str, Mapping[str, float]],
    path: list[str],
) -> float:
    """Sum edge weights along a discovered path."""
    return sum(float(graph[u][v]) for u, v in zip(path, path[1:]))


def ids_search(
    graph: Mapping[str, Mapping[str, float]],
    start: str,
    goal: str,
    max_depth: int | None = None,
) -> dict[str, Any]:
    """Find a fewest-hop path using Iterative Deepening Search (IDS).

    Inputs:
        graph: Adjacency mapping ``{node: {neighbour: cost}}``.
        start: Starting node identifier.
        goal: Target node identifier.
        max_depth: Optional maximum depth bound; defaults to ``max(len(graph) - 1, 0)``.

    Assumptions:
        Graph is finite. Within each depth-limited pass, cycles on the active
        path are blocked and a per-iteration ``best_depth`` map prunes nodes
        revisited at equal or greater depth so cyclic graphs remain tractable
        without sacrificing fewest-hop completeness.

    Complexity:
        Time: O(d * (V + E)) with per-iteration depth pruning (and O(b^d) on
            unpruned trees), where d is the shallowest goal depth.
        Space: O(V) for ``best_depth`` and O(d) for the recursion path.

    Limitations:
        Guarantees minimum edge count (like BFS), not minimum weighted cost.
        Re-explores shallower levels on each iteration, so ``expanded`` can be
        larger than BFS on the same graph.
    """
    if start not in graph or goal not in graph:
        return {"path": None, "cost": None, "expanded": 0}

    if start == goal:
        return {"path": [start], "cost": 0.0, "expanded": 0}

    depth_bound = max(len(graph) - 1, 0) if max_depth is None else max_depth
    total_expanded = 0

    for limit in range(depth_bound + 1):
        best_depth: dict[str, int] = {start: 0}
        on_path: set[str] = {start}
        path: list[str] = [start]
        cutoff_occurred = False

        def _dls(node: str, depth: int) -> bool:
            nonlocal total_expanded, cutoff_occurred
            if node == goal:
                return True
            if depth == limit:
                if graph.get(node):
                    cutoff_occurred = True
                return False

            total_expanded += 1
            next_depth = depth + 1

            for neighbour in graph.get(node, {}):
                if neighbour in on_path:
                    continue
                if next_depth >= best_depth.get(neighbour, limit + 1):
                    continue
                best_depth[neighbour] = next_depth
                on_path.add(neighbour)
                path.append(neighbour)
                if _dls(neighbour, next_depth):
                    return True
                path.pop()
                on_path.remove(neighbour)

            return False

        if _dls(start, 0):
            return {
                "path": list(path),
                "cost": _compute_path_cost(graph, path),
                "expanded": total_expanded,
            }

        if not cutoff_occurred:
            break

    return {"path": None, "cost": None, "expanded": total_expanded}
