"""Steepest-ascent Hill Climbing for constrained task scheduling."""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from typing import Any

from src.algorithms.optimization.schedule import (
    check_feasibility,
    decode_schedule,
    evaluate_schedule,
    normalize_tasks,
)


def _score_order(
    order: Sequence[Mapping[str, Any]],
    available_hours: float,
) -> tuple[float, list[dict[str, Any]], list[dict[str, Any]]]:
    scheduled, unscheduled = decode_schedule(order, available_hours)
    fitness = evaluate_schedule(scheduled, unscheduled, available_hours)
    return fitness, scheduled, unscheduled


def _generate_neighbors(
    order: list[dict[str, Any]],
    rng: random.Random,
    max_neighbors: int = 80,
) -> list[list[dict[str, Any]]]:
    """Generate swap and move-earlier neighbor orderings."""
    n = len(order)
    if n < 2:
        return []

    neighbors: list[list[dict[str, Any]]] = []
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    if len(pairs) > max_neighbors // 2:
        pairs = rng.sample(pairs, max_neighbors // 2)

    for i, j in pairs:
        swapped = list(order)
        swapped[i], swapped[j] = swapped[j], swapped[i]
        neighbors.append(swapped)

        moved = list(order)
        item = moved.pop(j)
        moved.insert(i, item)
        neighbors.append(moved)

    return neighbors


def hill_climbing_schedule(
    tasks: Sequence[Mapping[str, Any]],
    available_hours: float,
    seed: int = 42,
    max_iterations: int = 150,
) -> dict[str, Any]:
    """Optimize a task schedule using deterministic seeded Hill Climbing.

    Inputs:
        tasks: Sequence of task dicts with ``duration_hours``, ``priority``,
            and optional ``deadline_hour``.
        available_hours: Total available planning hours (>= 0).
        seed: Random seed controlling the starting permutation; identical seeds
            produce identical results.
        max_iterations: Maximum hill-climbing improvement steps.

    Assumptions:
        Tasks are non-preemptive and decoded greedily in permutation order so
        capacity and deadlines are never violated.

    Complexity:
        Time: O(max_iterations * min(N^2, max_neighbors) * N).
        Space: O(N + max_iterations).

    Limitations:
        Can stop at local optima when improving a schedule requires first
        reordering two or more tasks simultaneously.
    """
    normalized = normalize_tasks(tasks)
    all_fit, deadlines_feasible, reasons = check_feasibility(normalized, available_hours)

    if not normalized:
        return {
            "algorithm": "hill_climbing",
            "scheduled": [],
            "unscheduled": [],
            "total_hours": 0.0,
            "available_hours": float(available_hours),
            "fitness": 0.0,
            "all_tasks_fit": True,
            "deadlines_feasible": True,
            "infeasibility_reasons": [],
            "history": [0.0],
            "iterations": 0,
            "seed": seed,
        }

    rng = random.Random(seed)
    current_order = list(normalized)
    rng.shuffle(current_order)

    current_fitness, current_sched, current_unsched = _score_order(
        current_order, available_hours
    )
    history = [current_fitness]
    iterations = 0

    for _ in range(max_iterations):
        iterations += 1
        best_order = current_order
        best_fitness = current_fitness
        best_sched = current_sched
        best_unsched = current_unsched

        for candidate in _generate_neighbors(current_order, rng):
            cand_fitness, cand_sched, cand_unsched = _score_order(
                candidate, available_hours
            )
            if cand_fitness > best_fitness:
                best_order = candidate
                best_fitness = cand_fitness
                best_sched = cand_sched
                best_unsched = cand_unsched

        if best_fitness <= current_fitness:
            break

        current_order = best_order
        current_fitness = best_fitness
        current_sched = best_sched
        current_unsched = best_unsched
        history.append(current_fitness)

    total_hours = round(sum(float(t["duration_hours"]) for t in current_sched), 6)
    all_scheduled = len(current_unsched) == 0

    return {
        "algorithm": "hill_climbing",
        "scheduled": current_sched,
        "unscheduled": current_unsched,
        "total_hours": total_hours,
        "available_hours": float(available_hours),
        "fitness": current_fitness,
        "all_tasks_fit": all_fit and all_scheduled,
        "deadlines_feasible": deadlines_feasible,
        "infeasibility_reasons": reasons,
        "history": history,
        "iterations": iterations,
        "seed": seed,
    }
