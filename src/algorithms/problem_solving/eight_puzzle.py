"""8-puzzle solver using A* search with Manhattan distance heuristic."""

from __future__ import annotations

import heapq
from collections.abc import Sequence
from typing import Any

DEFAULT_GOAL_STATE: tuple[int, ...] = (1, 2, 3, 4, 5, 6, 7, 8, 0)

_MOVES = (
    ("Up", -1, 0),
    ("Down", 1, 0),
    ("Left", 0, -1),
    ("Right", 0, 1),
)


def normalize_board(board: Sequence[int] | Sequence[Sequence[int]]) -> tuple[int, ...]:
    """Flatten and validate a 3x3 or 9-element 8-puzzle state containing 0..8."""
    flat: list[int] = []
    for item in board:
        if isinstance(item, Sequence) and not isinstance(item, (str, bytes)):
            flat.extend(int(x) for x in item)
        else:
            flat.append(int(item))

    if len(flat) != 9 or set(flat) != set(range(9)):
        raise ValueError(
            f"8-puzzle board must be a permutation of digits 0..8 (got {flat!r})"
        )
    return tuple(flat)


def count_inversions(state: Sequence[int]) -> int:
    """Count tile inversions ignoring the blank tile (0)."""
    tiles = [x for x in state if x != 0]
    inversions = 0
    for i in range(len(tiles)):
        for j in range(i + 1, len(tiles)):
            if tiles[i] > tiles[j]:
                inversions += 1
    return inversions


def is_solvable(
    initial: Sequence[int] | Sequence[Sequence[int]],
    goal: Sequence[int] | Sequence[Sequence[int]] = DEFAULT_GOAL_STATE,
) -> bool:
    """Return True iff initial can reach goal via legal blank slides (same inversion parity)."""
    start_state = normalize_board(initial)
    goal_state = normalize_board(goal)
    return (count_inversions(start_state) % 2) == (count_inversions(goal_state) % 2)


def manhattan_distance(
    state: tuple[int, ...],
    goal: tuple[int, ...] = DEFAULT_GOAL_STATE,
) -> int:
    """Compute admissible Manhattan distance heuristic over tiles 1..8."""
    goal_pos = {tile: (idx // 3, idx % 3) for idx, tile in enumerate(goal) if tile != 0}
    total = 0
    for idx, tile in enumerate(state):
        if tile == 0:
            continue
        r, c = divmod(idx, 3)
        gr, gc = goal_pos[tile]
        total += abs(r - gr) + abs(c - gc)
    return total


def _neighbors(state: tuple[int, ...]) -> list[tuple[str, tuple[int, ...]]]:
    zero_idx = state.index(0)
    zr, zc = divmod(zero_idx, 3)
    out: list[tuple[str, tuple[int, ...]]] = []
    for move_name, dr, dc in _MOVES:
        nr, nc = zr + dr, zc + dc
        if 0 <= nr < 3 and 0 <= nc < 3:
            swap_idx = nr * 3 + nc
            lst = list(state)
            lst[zero_idx], lst[swap_idx] = lst[swap_idx], lst[zero_idx]
            out.append((move_name, tuple(lst)))
    return out


def solve_eight_puzzle(
    initial: Sequence[int] | Sequence[Sequence[int]],
    goal: Sequence[int] | Sequence[Sequence[int]] = DEFAULT_GOAL_STATE,
    max_expanded: int = 200_000,
) -> dict[str, Any]:
    """Solve the 8-puzzle using A* search and Manhattan distance.

    Inputs:
        initial: 9-element permutation of ``0..8`` (or 3x3 nested grid), ``0`` = blank.
        goal: Target permutation of ``0..8`` (defaults to ``1..8, 0``).
        max_expanded: Safety node expansion cap.

    Assumptions:
        3x3 sliding puzzle; two states are mutually reachable iff their
        non-blank inversion counts share the same parity. Manhattan distance
        is admissible and consistent, guaranteeing minimum-move solutions.

    Complexity:
        Time: O(b^d) worst case over the 9!/2 = 181,440 reachable states.
        Space: O(states visited) for open heap, g-scores, and parent links.

    Limitations:
        Solves 3x3 (8-puzzle) only; larger N-puzzles (e.g., 15-puzzle) require
        heavier heuristics such as IDA* with linear-conflict or pattern DBs.
    """
    start_state = normalize_board(initial)
    goal_state = normalize_board(goal)

    if not is_solvable(start_state, goal_state):
        return {
            "solvable": False,
            "initial": list(start_state),
            "goal": list(goal_state),
            "moves": None,
            "states": None,
            "steps": None,
            "expanded": 0,
            "reason": "Unsolvable 8-puzzle: inversion parity differs from goal state.",
        }

    if start_state == goal_state:
        return {
            "solvable": True,
            "initial": list(start_state),
            "goal": list(goal_state),
            "moves": [],
            "states": [list(start_state)],
            "steps": 0,
            "expanded": 0,
            "reason": "Initial state already matches goal.",
        }

    goal_pos = {tile: (idx // 3, idx % 3) for idx, tile in enumerate(goal_state) if tile != 0}

    def _h(s: tuple[int, ...]) -> int:
        dist = 0
        for idx, tile in enumerate(s):
            if tile == 0:
                continue
            r, c = divmod(idx, 3)
            gr, gc = goal_pos[tile]
            dist += abs(r - gr) + abs(c - gc)
        return dist

    g_scores: dict[tuple[int, ...], int] = {start_state: 0}
    came_from: dict[tuple[int, ...], tuple[tuple[int, ...], str] | None] = {start_state: None}
    open_heap: list[tuple[int, int, int, tuple[int, ...]]] = [(_h(start_state), 0, 0, start_state)]
    tie = 1
    expanded = 0

    while open_heap and expanded < max_expanded:
        _f, _tie, current_g, current = heapq.heappop(open_heap)
        if current_g > g_scores.get(current, 10**9):
            continue

        if current == goal_state:
            moves: list[str] = []
            states: list[list[int]] = []
            cursor: tuple[int, ...] | None = current
            while cursor is not None:
                states.append(list(cursor))
                link = came_from[cursor]
                if link is None:
                    break
                prev_state, move_name = link
                moves.append(move_name)
                cursor = prev_state
            moves.reverse()
            states.reverse()
            return {
                "solvable": True,
                "initial": list(start_state),
                "goal": list(goal_state),
                "moves": moves,
                "states": states,
                "steps": len(moves),
                "expanded": expanded,
                "reason": f"Solved optimally in {len(moves)} move(s).",
            }

        expanded += 1
        for move_name, nxt in _neighbors(current):
            tentative_g = current_g + 1
            if tentative_g < g_scores.get(nxt, 10**9):
                g_scores[nxt] = tentative_g
                came_from[nxt] = (current, move_name)
                heapq.heappush(open_heap, (tentative_g + _h(nxt), tie, tentative_g, nxt))
                tie += 1

    return {
        "solvable": True,
        "initial": list(start_state),
        "goal": list(goal_state),
        "moves": None,
        "states": None,
        "steps": None,
        "expanded": expanded,
        "reason": f"Exceeded expansion cap ({max_expanded}).",
    }
