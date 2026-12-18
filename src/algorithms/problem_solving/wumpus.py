"""Wumpus World environment and percept-only knowledge-based agent."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Mapping
from typing import Any

Coord = tuple[int, int]


def _adjacent_cells(pos: Coord, size: int) -> list[Coord]:
    """Return valid 4-neighbor grid coordinates in deterministic order."""
    x, y = pos
    candidates = [(x + 1, y), (x, y + 1), (x - 1, y), (x, y - 1)]
    return [(nx, ny) for nx, ny in candidates if 0 <= nx < size and 0 <= ny < size]


class WumpusEnvironment:
    """Hidden Wumpus World grid emitting only local percepts at the agent's cell."""

    def __init__(
        self,
        size: int = 4,
        pits: Iterable[Coord] = ((2, 0), (2, 2), (3, 3)),
        wumpus: Coord = (0, 2),
        gold: Coord = (1, 2),
    ) -> None:
        if size < 2 or size > 10:
            raise ValueError(f"Grid size must be in 2..10, got {size}")
        self.size = size
        self._pits: set[Coord] = {tuple(p) for p in pits}
        self._wumpus: Coord = tuple(wumpus)
        self._gold: Coord = tuple(gold)
        self.gold_grabbed = False
        self.wumpus_alive = True

        for coord in [*self._pits, self._wumpus, self._gold]:
            if not (0 <= coord[0] < size and 0 <= coord[1] < size):
                raise ValueError(f"Coordinate {coord} out of bounds for size {size}")
        if (0, 0) in self._pits or (0, 0) == self._wumpus:
            raise ValueError("Start cell (0, 0) cannot contain a pit or the Wumpus")

    def percepts_at(
        self,
        pos: Coord,
        *,
        bump: bool = False,
        scream: bool = False,
    ) -> dict[str, bool]:
        """Compute local percepts without exposing hidden coordinates."""
        neighbors = _adjacent_cells(pos, self.size)
        breeze = any(n in self._pits for n in neighbors)
        stench = self.wumpus_alive and (
            pos == self._wumpus or any(n == self._wumpus for n in neighbors)
        )
        glitter = (not self.gold_grabbed) and (pos == self._gold)
        return {
            "stench": stench,
            "breeze": breeze,
            "glitter": glitter,
            "bump": bump,
            "scream": scream,
        }

    def is_lethal(self, pos: Coord) -> bool:
        """Return True if stepping into pos kills the agent."""
        return (pos in self._pits) or (self.wumpus_alive and pos == self._wumpus)

    def summary(self) -> dict[str, Any]:
        """Return static layout summary for post-run reporting and visualization."""
        return {
            "size": self.size,
            "pits": [list(p) for p in sorted(self._pits)],
            "wumpus": list(self._wumpus),
            "gold": list(self._gold),
        }


class WumpusAgent:
    """Knowledge-based Wumpus agent that reasons strictly from local percepts.

    Inputs:
        size: Known grid dimension (NxN).

    Assumptions:
        Agent starts safely at ``(0, 0)`` and receives ONLY ``(pos, percepts)``
        per step—no hidden pit, Wumpus, or gold coordinates are provided.
        The agent only moves to cells logically proven free of pits and Wumpus.

    Complexity:
        Time: O(N^2) BFS planning per step over discovered safe cells.
        Space: O(N^2) propositional safety sets.

    Limitations:
        Cautious policy: if gold is surrounded by ambiguous breeze/stench cues
        with no guaranteed safe path, the agent safely retreats to ``(0, 0)`` and
        climbs out rather than guessing into potential hazards.
    """

    def __init__(self, size: int = 4) -> None:
        self.size = size
        self.visited: set[Coord] = {(0, 0)}
        self.safe: set[Coord] = {(0, 0)}
        self.no_pit: set[Coord] = {(0, 0)}
        self.no_wumpus: set[Coord] = {(0, 0)}
        self.possible_pits: set[Coord] = set()
        self.possible_wumpus: set[Coord] = set()
        self.has_gold = False

    def _update_knowledge(self, pos: Coord, percepts: Mapping[str, bool]) -> None:
        self.visited.add(pos)
        self.safe.add(pos)
        self.no_pit.add(pos)
        self.no_wumpus.add(pos)
        self.possible_pits.discard(pos)
        self.possible_wumpus.discard(pos)

        neighbors = _adjacent_cells(pos, self.size)

        if not percepts["breeze"]:
            for n in neighbors:
                self.no_pit.add(n)
                self.possible_pits.discard(n)
        else:
            for n in neighbors:
                if n not in self.no_pit:
                    self.possible_pits.add(n)

        if not percepts["stench"]:
            for n in neighbors:
                self.no_wumpus.add(n)
                self.possible_wumpus.discard(n)
        else:
            for n in neighbors:
                if n not in self.no_wumpus:
                    self.possible_wumpus.add(n)

        for n in neighbors:
            if n in self.no_pit and n in self.no_wumpus:
                self.safe.add(n)

    def _shortest_safe_step(self, start: Coord, targets: set[Coord]) -> Coord | None:
        """Find next adjacent move along the shortest path through known safe cells."""
        if not targets or start in targets:
            return None
        queue: deque[Coord] = deque([start])
        parent: dict[Coord, Coord | None] = {start: None}
        while queue:
            curr = queue.popleft()
            if curr in targets:
                step = curr
                while parent[step] is not None and parent[step] != start:
                    step = parent[step]  # type: ignore[assignment]
                return step
            for nxt in _adjacent_cells(curr, self.size):
                if nxt in self.safe and nxt not in parent:
                    parent[nxt] = curr
                    queue.append(nxt)
        return None

    def observe_and_decide(
        self,
        pos: Coord,
        percepts: Mapping[str, bool],
    ) -> dict[str, Any]:
        """Update knowledge from percepts alone and choose the next action."""
        self._update_knowledge(pos, percepts)

        if percepts.get("glitter") and not self.has_gold:
            self.has_gold = True
            return {"action": "grab", "target": pos}

        if self.has_gold:
            if pos == (0, 0):
                return {"action": "climb", "target": pos}
            next_step = self._shortest_safe_step(pos, {(0, 0)})
            if next_step is not None:
                return {"action": "move", "target": next_step}
            return {"action": "climb", "target": pos}

        unvisited_safe = self.safe - self.visited
        next_step = self._shortest_safe_step(pos, unvisited_safe)
        if next_step is not None:
            return {"action": "move", "target": next_step}

        # No unvisited safe cells remain; retreat safely to (0, 0) and climb out.
        if pos == (0, 0):
            return {"action": "climb", "target": pos}
        retreat_step = self._shortest_safe_step(pos, {(0, 0)})
        if retreat_step is not None:
            return {"action": "move", "target": retreat_step}
        return {"action": "climb", "target": pos}


def run_wumpus_simulation(
    size: int = 4,
    pits: Iterable[Coord] = ((2, 0), (2, 2), (3, 3)),
    wumpus: Coord = (0, 2),
    gold: Coord = (1, 2),
    max_steps: int = 60,
) -> dict[str, Any]:
    """Run a percept-only Wumpus World episode and return trace + outcome."""
    env = WumpusEnvironment(size=size, pits=pits, wumpus=wumpus, gold=gold)
    agent = WumpusAgent(size=size)

    pos: Coord = (0, 0)
    alive = True
    has_gold = False
    outcome = "max_steps"
    steps: list[dict[str, Any]] = []

    for step_idx in range(1, max_steps + 1):
        percepts = env.percepts_at(pos)
        decision = agent.observe_and_decide(pos, percepts)
        action = decision["action"]
        target = tuple(decision["target"])

        steps.append(
            {
                "step": step_idx,
                "position": list(pos),
                "percepts": dict(percepts),
                "action": action,
                "target": list(target),
                "safe_count": len(agent.safe),
            }
        )

        if action == "grab":
            if pos == env._gold and not env.gold_grabbed:
                env.gold_grabbed = True
                has_gold = True
        elif action == "move":
            pos = target  # type: ignore[assignment]
            if env.is_lethal(pos):
                alive = False
                outcome = "died"
                break
        elif action == "climb":
            if pos == (0, 0):
                outcome = "won" if has_gold else "escaped_no_gold"
                break

    return {
        "outcome": outcome,
        "has_gold": has_gold,
        "alive": alive,
        "total_steps": len(steps),
        "steps": steps,
        "visited": [list(c) for c in sorted(agent.visited)],
        "safe_discovered": [list(c) for c in sorted(agent.safe)],
        "world_summary": env.summary(),
    }
