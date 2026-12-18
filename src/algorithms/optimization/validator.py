"""Independent validator for task scheduling optimization outputs."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from src.algorithms.optimization.schedule import (
    check_feasibility,
    evaluate_schedule,
    normalize_tasks,
)


def validate_schedule_result(
    tasks: Sequence[Mapping[str, Any]],
    available_hours: float,
    result: Mapping[str, Any],
) -> tuple[bool, str]:
    """Independently verify capacity, deadlines, non-overlap, fitness, and feasibility."""
    required = {
        "scheduled",
        "unscheduled",
        "total_hours",
        "available_hours",
        "fitness",
        "all_tasks_fit",
        "deadlines_feasible",
        "infeasibility_reasons",
    }
    if not required.issubset(result.keys()):
        missing = sorted(required - set(result.keys()))
        return False, f"Missing required schedule result keys: {missing}"

    normalized = normalize_tasks(tasks)
    expected_ids = {t["id"] for t in normalized}
    task_by_id = {t["id"]: t for t in normalized}

    scheduled = result["scheduled"]
    unscheduled = result["unscheduled"]

    if not isinstance(scheduled, list) or not isinstance(unscheduled, list):
        return False, "scheduled and unscheduled must be lists"

    seen_ids: set[Any] = set()
    computed_total_hours = 0.0
    prev_end = 0.0

    for slot in scheduled:
        tid = slot.get("id")
        if tid not in task_by_id:
            return False, f"Unknown task id in scheduled output: {tid!r}"
        if tid in seen_ids:
            return False, f"Duplicate task id in schedule: {tid!r}"
        seen_ids.add(tid)

        start = float(slot["start_hour"])
        end = float(slot["end_hour"])
        duration = float(task_by_id[tid]["duration_hours"])
        deadline = task_by_id[tid]["deadline_hour"]

        if start < -1e-9 or start + 1e-9 < prev_end:
            return False, f"Overlapping or invalid start time for task {tid!r}: {start}"
        if not math.isclose(end - start, duration, rel_tol=1e-6, abs_tol=1e-6):
            return False, f"Slot duration mismatch for task {tid!r}"
        if end > available_hours + 1e-9:
            return False, f"Task {tid!r} exceeds available hours ({end} > {available_hours})"
        if deadline is not None and end > float(deadline) + 1e-9:
            return False, f"Task {tid!r} violates deadline ({end} > {deadline})"

        prev_end = end
        computed_total_hours += duration

    for item in unscheduled:
        tid = item.get("id")
        if tid not in task_by_id:
            return False, f"Unknown task id in unscheduled output: {tid!r}"
        if tid in seen_ids:
            return False, f"Task {tid!r} appears in both scheduled and unscheduled"
        seen_ids.add(tid)

    if seen_ids != expected_ids:
        return False, "Schedule output does not partition all input tasks"

    if computed_total_hours > available_hours + 1e-9:
        return False, f"Total scheduled hours {computed_total_hours} exceed {available_hours}"

    if not math.isclose(
        computed_total_hours, float(result["total_hours"]), rel_tol=1e-6, abs_tol=1e-6
    ):
        return False, "total_hours does not match summed scheduled task durations"

    expected_fitness = evaluate_schedule(scheduled, unscheduled, available_hours)
    if not math.isclose(
        expected_fitness, float(result["fitness"]), rel_tol=1e-6, abs_tol=1e-6
    ):
        return False, f"Fitness mismatch: reported {result['fitness']}, expected {expected_fitness}"

    _all_fit, expected_deadlines_ok, _reasons = check_feasibility(normalized, available_hours)
    if bool(result["deadlines_feasible"]) != expected_deadlines_ok:
        return False, "deadlines_feasible flag disagrees with independent EDF check"

    if not expected_deadlines_ok and not result["infeasibility_reasons"]:
        return False, "Infeasible deadlines must report at least one reason"

    return True, f"Valid schedule: {len(scheduled)} scheduled ({computed_total_hours:g}h / {available_hours:g}h)"


def validate_hourly_plan(plan: Mapping[str, Any]) -> tuple[bool, str]:
    """Independently verify non-overlap, horizon bounds, and max <=3h work blocks."""
    blocks = plan.get("blocks")
    window_hours = plan.get("window_hours")
    if not isinstance(blocks, list) or window_hours is None:
        return False, "Hourly plan must include blocks list and window_hours"

    horizon_min = int(round(float(window_hours) * 60))
    prev_end = 0
    for idx, blk in enumerate(blocks):
        s = int(blk["start_offset_min"])
        e = int(blk["end_offset_min"])
        if s < prev_end or e <= s or e > horizon_min:
            return False, f"Invalid or overlapping block at index {idx}: {s}..{e}"
        if blk.get("kind") == "task" and (e - s) > 180:
            return False, f"Work block exceeds 3h limit without break: {blk.get('title')}"
        prev_end = e

    return True, f"Valid hourly plan ({len(blocks)} blocks, {plan.get('work_hours', 0)}h work, 0 overlaps)"
