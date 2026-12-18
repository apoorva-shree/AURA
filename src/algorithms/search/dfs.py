"""Depth-First Search (DFS) over adjacency-dict graphs."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def _reconstruct_path(parent: dict[str, str | None], goal: str) -> list[str]:
    """Walk parent pointers backward from goal to start."""
    path: list[str] = []
    node: str | None = goal
    while node is not None:
        path.append(node)
        node = parent[node]
    path.reverse()
    return path


def _compute_path_cost(
    graph: Mapping[str, Mapping[str, float]],
    path: list[str],
) -> float:
    """Sum edge weights along the discovered path."""
    return sum(float(graph[u][v]) for u, v in zip(path, path[1:]))


def dfs_search(
    graph: Mapping[str, Mapping[str, float]],
    start: str,
    goal: str,
) -> dict[str, Any]:
    """Find a path from start to goal using iterative, cycle-safe Depth-First Search.

    Inputs:
        graph: Adjacency mapping ``{node: {neighbour: cost}}``.
        start: Starting node identifier.
        goal: Target node identifier.

    Assumptions:
        Graph edges are directed as given. Uses a visited set so cycles do not
        cause infinite loops, and an explicit stack so deep graphs do not hit
        Python recursion limits.

    Complexity:
        Time: O(V + E), where V is vertices and E is edges.
        Space: O(V) for the stack, visited set, and parent pointers.

    Limitations:
        Not optimal: DFS returns the first path found along its traversal order,
        which is generally neither the fewest-hop path nor the lowest-cost path.
    """
    if start not in graph or goal not in graph:
        return {"path": None, "cost": None, "expanded": 0}

    if start == goal:
        return {"path": [start], "cost": 0.0, "expanded": 0}

    stack: list[str] = [start]
    visited: set[str] = {start}
    parent: dict[str, str | None] = {start: None}
    expanded = 0

    while stack:
        current = stack.pop()
        if current == goal:
            path = _reconstruct_path(parent, goal)
            cost = _compute_path_cost(graph, path)
            return {"path": path, "cost": cost, "expanded": expanded}

        expanded += 1

        # Push in reverse adjacency order so popping visits neighbours in listed order.
        neighbours = list(graph.get(current, {}).keys())
        for neighbour in reversed(neighbours):
            if neighbour not in visited:
                visited.add(neighbour)
                parent[neighbour] = current
                stack.append(neighbour)

    return {"path": None, "cost": None, "expanded": expanded}
