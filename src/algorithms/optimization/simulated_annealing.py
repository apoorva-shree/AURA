"""Simulated Annealing for constrained task scheduling."""

from __future__ import annotations

import math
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


def _random_neighbor(order: list[dict[str, Any]], rng: random.Random) -> list[dict[str, Any]]:
    """Produce a random swap or re-insertion neighbor."""
    n = len(order)
    if n < 2:
        return list(order)
    neighbor = list(order)
    i, j = rng.sample(range(n), 2)
    if rng.random() < 0.5:
        neighbor[i], neighbor[j] = neighbor[j], neighbor[i]
    else:
        item = neighbor.pop(j)
        neighbor.insert(i, item)
    return neighbor


def simulated_annealing_schedule(
    tasks: Sequence[Mapping[str, Any]],
    available_hours: float,
    seed: int = 42,
    max_iterations: int = 400,
    initial_temp: float = 25.0,
    cooling_rate: float = 0.985,
    min_temp: float = 0.05,
) -> dict[str, Any]:
    """Optimize a task schedule using seeded Simulated Annealing.

    Inputs:
        tasks: Sequence of task dicts with ``duration_hours``, ``priority``,
            and optional ``deadline_hour``.
        available_hours: Total available planning hours (>= 0).
        seed: Random seed controlling initial state, neighbor sampling, and
            Metropolis acceptance; identical seeds repeat identically.
        max_iterations: Maximum annealing steps.
        initial_temp: Starting temperature (> 0).
        cooling_rate: Multiplicative cooling factor in (0, 1).
        min_temp: Stopping temperature threshold.

    Assumptions:
        Uses greedy constraint-safe decoding so intermediate and final states
        never exceed ``available_hours`` or scheduled task deadlines.

    Complexity:
        Time: O(max_iterations * N).
        Space: O(N + max_iterations).

    Limitations:
        Probabilistic metaheuristic; does not prove global optimality, and
        too-fast cooling can still converge prematurely.
    """
    normalized = normalize_tasks(tasks)
    all_fit, deadlines_feasible, reasons = check_feasibility(normalized, available_hours)

    if not normalized:
        return {
            "algorithm": "simulated_annealing",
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

    best_fitness = current_fitness
    best_sched = current_sched
    best_unsched = current_unsched

    history = [best_fitness]
    temp = float(initial_temp)
    iterations = 0

    for _ in range(max_iterations):
        if temp < min_temp:
            break
        iterations += 1

        candidate = _random_neighbor(current_order, rng)
        cand_fitness, cand_sched, cand_unsched = _score_order(candidate, available_hours)
        delta = cand_fitness - current_fitness

        if delta >= 0 or rng.random() < math.exp(delta / max(temp, 1e-9)):
            current_order = candidate
            current_fitness = cand_fitness
            current_sched = cand_sched
            current_unsched = cand_unsched

            if current_fitness > best_fitness:
                best_fitness = current_fitness
                best_sched = current_sched
                best_unsched = current_unsched

        history.append(best_fitness)
        temp *= cooling_rate

    total_hours = round(sum(float(t["duration_hours"]) for t in best_sched), 6)
    all_scheduled = len(best_unsched) == 0

    return {
        "algorithm": "simulated_annealing",
        "scheduled": best_sched,
        "unscheduled": best_unsched,
        "total_hours": total_hours,
        "available_hours": float(available_hours),
        "fitness": best_fitness,
        "all_tasks_fit": all_fit and all_scheduled,
        "deadlines_feasible": deadlines_feasible,
        "infeasibility_reasons": reasons,
        "history": history,
        "iterations": iterations,
        "seed": seed,
    }
