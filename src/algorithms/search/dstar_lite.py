"""D* Lite incremental heuristic search over dynamic weighted graphs."""

from __future__ import annotations

import heapq
import math
from collections import deque
from collections.abc import Callable, Mapping
from typing import Any


def _zero_heuristic(_u: str, _v: str) -> float:
    """Default admissible zero heuristic."""
    return 0.0


class DStarLite:
    """Incremental D* Lite planner supporting dynamic edge-cost updates.

    Inputs:
        graph: Adjacency mapping ``{node: {neighbour: cost}}`` with costs >= 0.
        start: Starting node identifier.
        goal: Target node identifier.
        heuristic: Optional admissible, consistent forward heuristic
            ``h(start_node, node) -> float`` estimating cost from ``start_node``
            to ``node``. Defaults to 0.

    Assumptions:
        All edge costs are finite and non-negative. D* Lite searches backward
        from ``goal`` to ``start``, maintaining ``g`` (current cost estimate to
        goal) and ``rhs`` (one-step lookahead cost to goal) so edge-cost
        changes only repair affected vertices during ``replan()``.

    Complexity:
        Initial planning: O((V + E) log V) worst case.
        Replanning after local edge changes: typically repairs only the
        inconsistent subgraph around changed edges rather than the full graph.

    Limitations:
        Does not allow negative edge weights. On graphs with many disconnected
        or unreachable changes, worst-case replanning can still touch O(V) nodes.
    """

    def __init__(
        self,
        graph: Mapping[str, Mapping[str, float]],
        start: str,
        goal: str,
        heuristic: Callable[[str, str], float] | None = None,
    ) -> None:
        self.start = start
        self.goal = goal
        self._last_start = start
        self._km = 0.0
        self._heuristic = heuristic if heuristic is not None else _zero_heuristic

        self._nodes: set[str] = set(graph.keys())
        self._succs: dict[str, dict[str, float]] = {u: {} for u in self._nodes}
        self._preds: dict[str, dict[str, float]] = {u: {} for u in self._nodes}

        for u, neighbours in graph.items():
            for v, raw_cost in neighbours.items():
                cost = float(raw_cost)
                if cost < 0:
                    raise ValueError(f"Negative edge weight {cost} on edge ({u}, {v})")
                if v not in self._nodes:
                    self._nodes.add(v)
                    self._succs[v] = {}
                    self._preds[v] = {}
                self._succs[u][v] = cost
                self._preds[v][u] = cost

        self._valid_endpoints = start in self._nodes and goal in self._nodes
        self._reset_state()

    def _reset_state(self) -> None:
        """Reset g, rhs, and priority queue state for a clean solve."""
        self.g: dict[str, float] = {u: math.inf for u in self._nodes}
        self.rhs: dict[str, float] = {u: math.inf for u in self._nodes}
        self._heap: list[tuple[float, float, int, str]] = []
        self._active_entry: dict[str, tuple[int, tuple[float, float]]] = {}
        self._entry_seq = 0

        if self._valid_endpoints:
            self.rhs[self.goal] = 0.0
            self._insert(self.goal, self._calculate_key(self.goal))

    def _calculate_key(self, node: str) -> tuple[float, float]:
        min_val = min(self.g[node], self.rhs[node])
        if math.isinf(min_val):
            return (math.inf, math.inf)
        h_val = float(self._heuristic(self.start, node))
        return (min_val + h_val + self._km, min_val)

    def _insert(self, node: str, key: tuple[float, float]) -> None:
        self._entry_seq += 1
        entry_id = self._entry_seq
        self._active_entry[node] = (entry_id, key)
        heapq.heappush(self._heap, (key[0], key[1], entry_id, node))

    def _remove(self, node: str) -> None:
        self._active_entry.pop(node, None)

    def _pop_valid(self) -> tuple[tuple[float, float], str] | None:
        while self._heap:
            k1, k2, entry_id, node = heapq.heappop(self._heap)
            active = self._active_entry.get(node)
            if active is not None and active[0] == entry_id:
                del self._active_entry[node]
                return (k1, k2), node
        return None

    def _top_key(self) -> tuple[float, float]:
        while self._heap:
            k1, k2, entry_id, node = self._heap[0]
            active = self._active_entry.get(node)
            if active is not None and active[0] == entry_id:
                return (k1, k2)
            heapq.heappop(self._heap)
        return (math.inf, math.inf)

    @staticmethod
    def _values_equal(a: float, b: float) -> bool:
        if math.isinf(a) and math.isinf(b):
            return True
        if math.isinf(a) or math.isinf(b):
            return False
        return math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12)

    def _update_vertex(self, node: str) -> None:
        if node != self.goal:
            best = math.inf
            for succ, cost in self._succs.get(node, {}).items():
                candidate = cost + self.g[succ]
                if candidate < best:
                    best = candidate
            self.rhs[node] = best

        self._remove(node)
        if not self._values_equal(self.g[node], self.rhs[node]):
            self._insert(node, self._calculate_key(node))

    def _extract_path(self) -> list[str] | None:
        """Extract a cycle-free optimal path along tight shortest-path edges."""
        if not self._valid_endpoints or math.isinf(self.g[self.start]):
            return None
        if self.start == self.goal:
            return [self.start]

        queue: deque[str] = deque([self.start])
        parent: dict[str, str | None] = {self.start: None}

        while queue:
            curr = queue.popleft()
            if curr == self.goal:
                path: list[str] = []
                node: str | None = self.goal
                while node is not None:
                    path.append(node)
                    node = parent[node]
                path.reverse()
                return path

            for nxt in sorted(self._succs.get(curr, {})):
                if nxt in parent or math.isinf(self.g[nxt]):
                    continue
                edge_cost = self._succs[curr][nxt]
                if math.isclose(
                    edge_cost + self.g[nxt],
                    self.g[curr],
                    rel_tol=1e-9,
                    abs_tol=1e-9,
                ):
                    parent[nxt] = curr
                    queue.append(nxt)

        return None

    def current_graph(self) -> dict[str, dict[str, float]]:
        """Return a shallow copy of the current dynamic adjacency map."""
        return {u: dict(edges) for u, edges in self._succs.items()}

    def update_edge_cost(self, u: str, v: str, new_cost: float | None) -> None:
        """Update or block (``None`` / ``math.inf``) a directed edge ``(u, v)``."""
        if u not in self._nodes or v not in self._nodes:
            raise ValueError(f"Unknown edge endpoints ({u!r}, {v!r})")

        if new_cost is None or math.isinf(new_cost):
            self._succs[u].pop(v, None)
            self._preds[v].pop(u, None)
        else:
            cost = float(new_cost)
            if cost < 0:
                raise ValueError(f"Negative edge weight {cost} on edge ({u}, {v})")
            self._succs[u][v] = cost
            self._preds[v][u] = cost

        if self._valid_endpoints:
            self._update_vertex(u)

    def move_start(self, new_start: str) -> None:
        """Advance the agent's start node while preserving accumulated search state."""
        if new_start not in self._nodes:
            raise ValueError(f"Unknown start node {new_start!r}")
        if self._valid_endpoints and new_start != self.start:
            self._km += float(self._heuristic(self._last_start, new_start))
            self._last_start = new_start
        self.start = new_start

    def compute_shortest_path(self) -> dict[str, Any]:
        """Compute or repair the shortest path and return ``{path, cost, expanded}``."""
        if not self._valid_endpoints:
            return {"path": None, "cost": None, "expanded": 0}

        if self.start == self.goal:
            return {"path": [self.start], "cost": 0.0, "expanded": 0}

        expanded = self._run_repair_loop()
        path = self._extract_path()

        # If edge-cost increases left a stale zero-cost cycle fixed point,
        # reset search state and recompute cleanly from goal.
        if path is None and not math.isinf(self.g[self.start]):
            self._reset_state()
            expanded += self._run_repair_loop()
            path = self._extract_path()

        if path is None:
            return {"path": None, "cost": None, "expanded": expanded}

        cost = sum(self._succs[a][b] for a, b in zip(path, path[1:]))
        return {"path": path, "cost": float(cost), "expanded": expanded}

    def _run_repair_loop(self) -> int:
        """Run the D* Lite priority-queue repair loop and return expanded count."""
        expanded = 0
        while (
            self._top_key() < self._calculate_key(self.start)
            or not self._values_equal(self.rhs[self.start], self.g[self.start])
        ):
            popped = self._pop_valid()
            if popped is None:
                break
            k_old, u = popped
            expanded += 1
            k_new = self._calculate_key(u)

            if k_old < k_new:
                self._insert(u, k_new)
            elif self.g[u] > self.rhs[u]:
                self.g[u] = self.rhs[u]
                for pred in list(self._preds.get(u, {}).keys()):
                    self._update_vertex(pred)
            else:
                self.g[u] = math.inf
                for vertex in list(self._preds.get(u, {}).keys()) + [u]:
                    self._update_vertex(vertex)
        return expanded

    def replan(self) -> dict[str, Any]:
        """Alias for ``compute_shortest_path()`` after edge-cost updates."""
        return self.compute_shortest_path()


def dstar_lite_search(
    graph: Mapping[str, Mapping[str, float]],
    start: str,
    goal: str,
    heuristic: Callable[[str, str], float] | None = None,
) -> dict[str, Any]:
    """Run one-shot D* Lite planning matching the standard search contract."""
    planner = DStarLite(graph, start, goal, heuristic=heuristic)
    return planner.compute_shortest_path()
