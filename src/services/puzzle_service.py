"""Service layer for 8-puzzle, Towers of Hanoi, and Wumpus World."""

from __future__ import annotations

import time
from collections.abc import Iterable, Sequence
from typing import Any

from src.algorithms.problem_solving import (
    DEFAULT_GOAL_STATE,
    run_wumpus_simulation,
    solve_eight_puzzle,
    solve_hanoi,
    validate_eight_puzzle_result,
    validate_hanoi_result,
    validate_wumpus_result,
)

EIGHT_PUZZLE_PRESETS: dict[str, list[int]] = {
    "Solvable (Medium)": [4, 1, 3, 7, 2, 5, 0, 8, 6],
    "Solvable (Easy - 2 moves)": [1, 2, 3, 4, 5, 6, 0, 7, 8],
    "Unsolvable (Parity Mismatch)": [1, 2, 3, 4, 5, 6, 8, 7, 0],
}

WUMPUS_PRESETS: dict[str, dict[str, Any]] = {
    "Standard Solvable World": {
        "size": 4,
        "pits": [(2, 0), (2, 2), (3, 3)],
        "wumpus": (0, 2),
        "gold": (1, 2),
    },
    "Hazard-Blocked Safe Retreat": {
        "size": 4,
        "pits": [(1, 0), (0, 1)],
        "wumpus": (2, 2),
        "gold": (3, 3),
    },
}


def run_eight_puzzle(
    initial: Sequence[int] | Sequence[Sequence[int]],
    goal: Sequence[int] | Sequence[Sequence[int]] = DEFAULT_GOAL_STATE,
) -> dict[str, Any]:
    """Solve 8-puzzle and validate output independently."""
    t0 = time.perf_counter()
    result = solve_eight_puzzle(initial, goal=goal)
    timing_ms = round((time.perf_counter() - t0) * 1000, 3)
    validated, validation_message = validate_eight_puzzle_result(initial, result, goal=goal)
    return {
        "result": result,
        "validated": validated,
        "validation_message": validation_message,
        "timing_ms": timing_ms,
    }


def run_hanoi(
    n_disks: int,
    source: str = "A",
    auxiliary: str = "B",
    target: str = "C",
) -> dict[str, Any]:
    """Solve Towers of Hanoi and validate output independently."""
    t0 = time.perf_counter()
    result = solve_hanoi(n_disks, source=source, auxiliary=auxiliary, target=target)
    timing_ms = round((time.perf_counter() - t0) * 1000, 3)
    validated, validation_message = validate_hanoi_result(n_disks, result)
    return {
        "result": result,
        "validated": validated,
        "validation_message": validation_message,
        "timing_ms": timing_ms,
    }


def run_wumpus(
    size: int = 4,
    pits: Iterable[tuple[int, int]] = ((2, 0), (2, 2), (3, 3)),
    wumpus: tuple[int, int] = (0, 2),
    gold: tuple[int, int] = (1, 2),
) -> dict[str, Any]:
    """Run Wumpus World simulation and validate percept-only agent steps."""
    t0 = time.perf_counter()
    result = run_wumpus_simulation(size=size, pits=pits, wumpus=wumpus, gold=gold)
    timing_ms = round((time.perf_counter() - t0) * 1000, 3)
    validated, validation_message = validate_wumpus_result(result)
    return {
        "result": result,
        "validated": validated,
        "validation_message": validation_message,
        "timing_ms": timing_ms,
    }
