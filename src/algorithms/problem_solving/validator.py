"""Independent validators for 8-puzzle, Towers of Hanoi, and Wumpus World."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from src.algorithms.problem_solving.eight_puzzle import (
    DEFAULT_GOAL_STATE,
    is_solvable,
    normalize_board,
)

_MOVE_DELTAS = {
    "Up": (-1, 0),
    "Down": (1, 0),
    "Left": (0, -1),
    "Right": (0, 1),
}


def validate_eight_puzzle_result(
    initial: Sequence[int] | Sequence[Sequence[int]],
    result: Mapping[str, Any],
    goal: Sequence[int] | Sequence[Sequence[int]] = DEFAULT_GOAL_STATE,
) -> tuple[bool, str]:
    """Independently verify solvability detection and step-by-step blank slides."""
    start_state = normalize_board(initial)
    goal_state = normalize_board(goal)
    expected_solvable = is_solvable(start_state, goal_state)

    if bool(result.get("solvable")) != expected_solvable:
        return False, "Solvability flag disagrees with inversion-parity check"

    if not expected_solvable:
        if result.get("moves") is not None or result.get("states") is not None:
            return False, "Unsolvable puzzle must not return moves or states"
        return True, "Confirmed unsolvable 8-puzzle via inversion parity"

    moves = result.get("moves")
    states = result.get("states")
    if not isinstance(moves, list) or not isinstance(states, list):
        return False, "Solvable puzzle must return lists of moves and states"
    if len(states) != len(moves) + 1:
        return False, "States length must equal len(moves) + 1"
    if tuple(states[0]) != start_state or tuple(states[-1]) != goal_state:
        return False, "Start or goal state mismatch in 8-puzzle solution"

    curr = list(start_state)
    for idx, move_name in enumerate(moves):
        if move_name not in _MOVE_DELTAS:
            return False, f"Invalid 8-puzzle move {move_name!r}"
        dr, dc = _MOVE_DELTAS[move_name]
        z = curr.index(0)
        zr, zc = divmod(z, 3)
        nr, nc = zr + dr, zc + dc
        if not (0 <= nr < 3 and 0 <= nc < 3):
            return False, f"Out-of-bounds move {move_name} at step {idx + 1}"
        nxt = list(curr)
        swap_idx = nr * 3 + nc
        nxt[z], nxt[swap_idx] = nxt[swap_idx], nxt[z]
        if nxt != list(states[idx + 1]):
            return False, f"State mismatch after move {move_name} at step {idx + 1}"
        curr = nxt

    return True, f"Valid 8-puzzle solution in {len(moves)} move(s)"


def validate_hanoi_result(
    n_disks: int,
    result: Mapping[str, Any],
) -> tuple[bool, str]:
    """Independently simulate Towers of Hanoi moves and check 2^n - 1 count."""
    expected_count = (1 << n_disks) - 1
    moves = result.get("moves")
    if not isinstance(moves, list):
        return False, "Hanoi moves must be a list"
    if len(moves) != expected_count or result.get("move_count") != expected_count:
        return False, f"Expected {expected_count} moves (2^{n_disks} - 1), got {len(moves)}"

    src = str(result.get("source", "A"))
    aux = str(result.get("auxiliary", "B"))
    dst = str(result.get("target", "C"))
    pegs: dict[str, list[int]] = {
        src: list(range(n_disks, 0, -1)),
        aux: [],
        dst: [],
    }

    for idx, move in enumerate(moves, start=1):
        from_peg = move.get("from_peg")
        to_peg = move.get("to_peg")
        disk = move.get("disk")
        if from_peg not in pegs or to_peg not in pegs or from_peg == to_peg:
            return False, f"Invalid peg transition at step {idx}: {move!r}"
        if not pegs[from_peg]:
            return False, f"Attempted move from empty peg {from_peg} at step {idx}"
        top = pegs[from_peg].pop()
        if top != disk:
            return False, f"Disk mismatch at step {idx}: expected {top}, got {disk}"
        if pegs[to_peg] and pegs[to_peg][-1] < top:
            return False, f"Illegal placement of disk {top} onto smaller disk {pegs[to_peg][-1]}"
        pegs[to_peg].append(top)

    if pegs[src] or pegs[aux] or pegs[dst] != list(range(n_disks, 0, -1)):
        return False, "Final peg configuration does not place all disks on target peg"

    return True, f"Verified {expected_count} legal Hanoi moves (2^{n_disks} - 1)"


def validate_wumpus_result(result: Mapping[str, Any]) -> tuple[bool, str]:
    """Independently verify Wumpus simulation step adjacency and safety."""
    steps = result.get("steps")
    world = result.get("world_summary", {})
    size = int(world.get("size", 4))
    pits = {tuple(p) for p in world.get("pits", [])}
    wumpus = tuple(world.get("wumpus", (-1, -1)))
    gold = tuple(world.get("gold", (-1, -1)))

    if not isinstance(steps, list) or not steps:
        return False, "Wumpus steps must be a non-empty list"

    curr = tuple(steps[0]["position"])
    if curr != (0, 0):
        return False, f"Agent must start at (0, 0), got {curr}"

    has_gold = False
    for idx, step in enumerate(steps, start=1):
        pos = tuple(step["position"])
        if pos != curr:
            return False, f"Position discontinuity at step {idx}"
        action = step["action"]
        target = tuple(step["target"])
        if action == "move":
            manhattan = abs(target[0] - pos[0]) + abs(target[1] - pos[1])
            if manhattan != 1 or not (0 <= target[0] < size and 0 <= target[1] < size):
                return False, f"Illegal move from {pos} to {target} at step {idx}"
            if target in pits or target == wumpus:
                return False, f"Agent stepped onto hazard at {target}"
            curr = target
        elif action == "grab":
            if pos != gold:
                return False, f"Agent grabbed without gold at {pos}"
            has_gold = True
        elif action == "climb":
            if pos != (0, 0):
                return False, f"Agent climbed outside exit (0, 0) at {pos}"
        else:
            return False, f"Unknown action {action!r}"

    if result.get("has_gold") != has_gold:
        return False, "has_gold flag does not match simulated actions"

    return True, f"Valid Wumpus run ({result.get('outcome')}, {len(steps)} step(s))"
