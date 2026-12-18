"""Breadth-First Search (BFS) over adjacency-dict graphs."""

from __future__ import annotations

from collections import deque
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
    """Sum edge weights along a discovered path."""
    total = 0.0
    for u, v in zip(path, path[1:]):
        total += float(graph[u][v])
    return total


def bfs_search(
    graph: Mapping[str, Mapping[str, float]],
    start: str,
    goal: str,
) -> dict[str, Any]:
    """Find the fewest-edge path from start to goal using Breadth-First Search.

    Inputs:
        graph: Adjacency mapping ``{node: {neighbour: cost}}``.
        start: Starting node identifier.
        goal: Target node identifier.

    Assumptions:
        Graph edges are directed as given (for undirected graphs, include both
        directions). BFS explores level by level and ignores edge weights when
        choosing the path, then sums actual edge weights for the returned cost.

    Complexity:
        Time: O(V + E), where V is vertices and E is edges.
        Space: O(V) for the queue, visited set, and parent map.

    Limitations:
        Guarantees minimum hop count only; on graphs with varying positive edge
        weights, the fewest-hop path is not necessarily the lowest-cost path.
    """
    if start not in graph or goal not in graph:
        return {"path": None, "cost": None, "expanded": 0}

    if start == goal:
        return {"path": [start], "cost": 0.0, "expanded": 0}

    queue: deque[str] = deque([start])
    visited: set[str] = {start}
    parent: dict[str, str | None] = {start: None}
    expanded = 0

    while queue:
        current = queue.popleft()
        expanded += 1

        for neighbour in graph.get(current, {}):
            if neighbour in visited:
                continue
            visited.add(neighbour)
            parent[neighbour] = current

            if neighbour == goal:
                path = _reconstruct_path(parent, goal)
                cost = _compute_path_cost(graph, path)
                return {"path": path, "cost": cost, "expanded": expanded}

            queue.append(neighbour)

    return {"path": None, "cost": None, "expanded": expanded}
