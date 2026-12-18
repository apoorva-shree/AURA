"""Schedule representation, feasibility checking, and fitness evaluation."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any


def normalize_tasks(tasks: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Validate and normalize raw task mappings into clean optimization records."""
    normalized: list[dict[str, Any]] = []
    seen_ids: set[Any] = set()

    for idx, raw in enumerate(tasks):
        task_id = raw.get("id", idx + 1)
        if task_id in seen_ids:
            raise ValueError(f"Duplicate task id: {task_id!r}")
        seen_ids.add(task_id)

        title = str(raw.get("title", f"Task {task_id}")).strip()
        if not title:
            raise ValueError(f"Task {task_id!r} must have a non-empty title")

        duration = float(raw["duration_hours"])
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError(f"Task {title!r} duration_hours must be > 0, got {duration}")

        priority = int(raw.get("priority", 3))
        if priority < 1 or priority > 5:
            raise ValueError(f"Task {title!r} priority must be in 1..5, got {priority}")

        raw_deadline = raw.get("deadline_hour")
        deadline = None if raw_deadline is None else float(raw_deadline)
        if deadline is not None and (not math.isfinite(deadline) or deadline < 0):
            raise ValueError(f"Task {title!r} deadline_hour must be >= 0, got {deadline}")

        normalized.append(
            {
                "id": task_id,
                "title": title,
                "duration_hours": duration,
                "priority": priority,
                "deadline_hour": deadline,
                "category": str(raw.get("category", "general")),
            }
        )

    return normalized


def check_feasibility(
    tasks: Sequence[Mapping[str, Any]],
    available_hours: float,
) -> tuple[bool, bool, list[str]]:
    """Check whether all tasks fit and whether all deadlines are jointly feasible.

    Uses the Earliest-Deadline-First (EDF) necessary and sufficient condition
    for unit-release tasks: sorting deadline-constrained tasks by ascending
    ``deadline_hour`` must keep cumulative time <= ``min(deadline_hour, available_hours)``.

    Returns:
        (all_tasks_fit, deadlines_feasible, reasons)
    """
    if not math.isfinite(available_hours) or available_hours < 0:
        raise ValueError(f"available_hours must be finite and >= 0, got {available_hours}")

    reasons: list[str] = []
    total_duration = sum(float(t["duration_hours"]) for t in tasks)
    all_fit = total_duration <= available_hours + 1e-9
    if not all_fit:
        reasons.append(
            f"Total requested hours ({total_duration:g}h) exceed available hours ({available_hours:g}h)."
        )

    deadline_tasks = sorted(
        (t for t in tasks if t.get("deadline_hour") is not None),
        key=lambda t: float(t["deadline_hour"]),
    )
    deadlines_feasible = True
    cumulative = 0.0
    for task in deadline_tasks:
        duration = float(task["duration_hours"])
        deadline = float(task["deadline_hour"])
        if duration > deadline + 1e-9:
            deadlines_feasible = False
            reasons.append(
                f"Task '{task['title']}' needs {duration:g}h but its deadline is {deadline:g}h."
            )
            continue
        cumulative += duration
        effective_limit = min(deadline, available_hours)
        if cumulative > effective_limit + 1e-9:
            deadlines_feasible = False
            reasons.append(
                f"Deadline conflict by hour {deadline:g}: cumulative duration {cumulative:g}h "
                f"exceeds limit {effective_limit:g}h."
            )
            break

    return all_fit and deadlines_feasible, deadlines_feasible, reasons


def decode_schedule(
    ordered_tasks: Sequence[Mapping[str, Any]],
    available_hours: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Pack an ordered task sequence into valid non-overlapping time slots.

    Every scheduled task strictly satisfies:
        - ``end_hour <= available_hours``
        - ``end_hour <= deadline_hour`` (when a deadline is set)
    """
    scheduled: list[dict[str, Any]] = []
    unscheduled: list[dict[str, Any]] = []
    current_hour = 0.0

    for task in ordered_tasks:
        duration = float(task["duration_hours"])
        deadline = task.get("deadline_hour")
        end_hour = current_hour + duration

        if end_hour > available_hours + 1e-9:
            unscheduled.append(
                {
                    **task,
                    "reason": f"Exceeds available hours ({end_hour:g}h > {available_hours:g}h).",
                }
            )
            continue

        if deadline is not None and end_hour > float(deadline) + 1e-9:
            unscheduled.append(
                {
                    **task,
                    "reason": f"Would miss deadline ({end_hour:g}h > {float(deadline):g}h).",
                }
            )
            continue

        scheduled.append(
            {
                **task,
                "start_hour": round(current_hour, 6),
                "end_hour": round(end_hour, 6),
            }
        )
        current_hour = end_hour

    return scheduled, unscheduled


def evaluate_schedule(
    scheduled: Sequence[Mapping[str, Any]],
    unscheduled: Sequence[Mapping[str, Any]],
    available_hours: float,
) -> float:
    """Score a decoded, constraint-respecting schedule.

    Inputs:
        scheduled: Placed tasks with ``start_hour``, ``end_hour``, ``duration_hours``,
            ``priority``, and optional ``deadline_hour``.
        unscheduled: Tasks omitted due to capacity or deadline bounds.
        available_hours: Total planning budget in hours.

    Assumptions:
        Candidate schedules come from ``decode_schedule`` so capacity and
        deadlines are already respected. Higher fitness is better.

    Complexity:
        O(N), where N is the total number of tasks.

    Limitations:
        Linear weighted objective; assumes tasks are non-preemptive and
        independent (no precedence graph between tasks).
    """
    if not scheduled and not unscheduled:
        return 0.0

    priority_score = sum(float(t["priority"]) * 10.0 for t in scheduled)
    utilization_score = sum(float(t["duration_hours"]) for t in scheduled) * 1.5

    deadline_bonus = 0.0
    for task in scheduled:
        deadline = task.get("deadline_hour")
        if deadline is not None:
            slack = max(0.0, float(deadline) - float(task["end_hour"]))
            deadline_bonus += 5.0 + 0.25 * slack

    missed_deadline_penalty = sum(
        3.0 for t in unscheduled if t.get("deadline_hour") is not None
    )

    total_hours = sum(float(t["duration_hours"]) for t in scheduled)
    overflow_penalty = max(0.0, total_hours - available_hours) * 100.0

    return round(
        priority_score
        + utilization_score
        + deadline_bonus
        - missed_deadline_penalty
        - overflow_penalty,
        6,
    )


def parse_start_minutes(start_time: str | None) -> int | None:
    """Parse 'HH:MM', '11am', or '11:30 pm' into minutes from midnight."""
    if not start_time:
        return None
    raw = start_time.strip().lower()
    import re

    m = re.match(r"^(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$", raw)
    if not m:
        return None
    hour = int(m.group(1))
    minute = int(m.group(2) or 0)
    ampm = m.group(3)
    if minute < 0 or minute >= 60:
        return None
    if ampm == "pm" and hour != 12:
        hour += 12
    elif ampm == "am" and hour == 12:
        hour = 0
    if hour < 0 or hour >= 24:
        return None
    return hour * 60 + minute


def format_clock(start_min: int, offset_min: int) -> str:
    """Format an offset in minutes from start_min as HH:MM (24-hour clock)."""
    total = (start_min + offset_min) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"


def build_hourly_plan(
    tasks: Sequence[Mapping[str, Any]],
    *,
    start_time: str | None = None,
    window_hours: float = 24.0,
    sleep_hours: float = 7.0,
    max_block_hours: float = 3.0,
    break_minutes: int = 15,
) -> dict[str, Any]:
    """Build a deterministic priority-first hour-by-hour schedule with sleep & breaks.

    Inputs:
        tasks: Normalized task dicts with ``title``, ``duration_hours``, ``priority``.
        start_time: Optional clock start string (e.g. ``"11:00"``); defaults to ``"09:00"`` if None.
        window_hours: Total planning horizon in hours (default 24h).
        sleep_hours: Sleep block duration in hours (default 7h when window >= 14h).
        max_block_hours: Split any task exceeding this into blocks with breaks (default 3h).
        break_minutes: Break duration in minutes between work blocks (default 15 min).

    Assumptions:
        Higher priority runs first. Sleep is placed during the natural night window
        starting around 23:00 inside the horizon when ``sleep_hours > 0``.
    """
    normalized = normalize_tasks(tasks)
    start_min = parse_start_minutes(start_time)
    if start_min is None:
        start_min = 9 * 60

    horizon_min = int(round(float(window_hours) * 60))
    effective_sleep_h = float(sleep_hours) if float(window_hours) >= float(sleep_hours) + 1.0 else 0.0
    sleep_min = int(round(effective_sleep_h * 60))

    # Choose natural night sleep start (~23:00) clamped inside [0, horizon_min - sleep_min]
    sleep_range: tuple[int, int] | None = None
    if sleep_min > 0 and horizon_min >= sleep_min:
        night_offset = (23 * 60 - start_min) % (24 * 60)
        if night_offset + sleep_min > horizon_min:
            night_offset = max(0, horizon_min - sleep_min)
        sleep_range = (night_offset, night_offset + sleep_min)

    ordered = sorted(
        enumerate(normalized),
        key=lambda pair: (-int(pair[1]["priority"]), pair[0]),
    )

    blocks: list[dict[str, Any]] = []
    unscheduled: list[dict[str, Any]] = []

    if sleep_range is not None:
        blocks.append(
            {
                "kind": "sleep",
                "title": "Sleep",
                "start_offset_min": sleep_range[0],
                "end_offset_min": sleep_range[1],
                "start_clock": format_clock(start_min, sleep_range[0]),
                "end_clock": format_clock(start_min, sleep_range[1]),
                "duration_hours": round(sleep_min / 60.0, 2),
                "priority": None,
            }
        )

    # Free work segments around sleep
    if sleep_range is None:
        free_segments = [(0, horizon_min)]
    else:
        free_segments = []
        if sleep_range[0] > 0:
            free_segments.append((0, sleep_range[0]))
        if sleep_range[1] < horizon_min:
            free_segments.append((sleep_range[1], horizon_min))

    seg_idx = 0
    cursor = free_segments[0][0] if free_segments else 0
    max_block_min = int(round(max_block_hours * 60))
    has_prior_work_in_seg = False

    for _orig_idx, task in ordered:
        rem_min = int(round(float(task["duration_hours"]) * 60))
        total_parts = max(1, math.ceil(rem_min / max_block_min))
        part_num = 1
        scheduled_min_for_task = 0

        while rem_min > 0:
            while seg_idx < len(free_segments) and cursor >= free_segments[seg_idx][1]:
                seg_idx += 1
                if seg_idx < len(free_segments):
                    cursor = free_segments[seg_idx][0]
                    has_prior_work_in_seg = False

            if seg_idx >= len(free_segments):
                break

            seg_end = free_segments[seg_idx][1]
            if has_prior_work_in_seg:
                if cursor + break_minutes >= seg_end:
                    seg_idx += 1
                    if seg_idx < len(free_segments):
                        cursor = free_segments[seg_idx][0]
                        has_prior_work_in_seg = False
                    continue
                blocks.append(
                    {
                        "kind": "break",
                        "title": "Break",
                        "start_offset_min": cursor,
                        "end_offset_min": cursor + break_minutes,
                        "start_clock": format_clock(start_min, cursor),
                        "end_clock": format_clock(start_min, cursor + break_minutes),
                        "duration_hours": round(break_minutes / 60.0, 2),
                        "priority": None,
                    }
                )
                cursor += break_minutes

            avail_in_seg = seg_end - cursor
            if avail_in_seg <= 0:
                seg_idx += 1
                if seg_idx < len(free_segments):
                    cursor = free_segments[seg_idx][0]
                    has_prior_work_in_seg = False
                continue

            chunk = min(rem_min, max_block_min, avail_in_seg)
            label = (
                f"{task['title']} (Part {part_num}/{total_parts})"
                if total_parts > 1
                else task["title"]
            )
            blocks.append(
                {
                    "kind": "task",
                    "task_id": task["id"],
                    "title": label,
                    "base_title": task["title"],
                    "start_offset_min": cursor,
                    "end_offset_min": cursor + chunk,
                    "start_clock": format_clock(start_min, cursor),
                    "end_clock": format_clock(start_min, cursor + chunk),
                    "duration_hours": round(chunk / 60.0, 2),
                    "priority": task["priority"],
                }
            )
            cursor += chunk
            rem_min -= chunk
            scheduled_min_for_task += chunk
            part_num += 1
            has_prior_work_in_seg = True

        if rem_min > 0:
            unscheduled.append(
                {
                    "title": task["title"],
                    "missing_hours": round(rem_min / 60.0, 2),
                    "priority": task["priority"],
                    "reason": "Not enough time left in planning window after higher-priority tasks and sleep.",
                }
            )

    blocks.sort(key=lambda b: (b["start_offset_min"], b["end_offset_min"]))
    work_hours = round(
        sum(b["end_offset_min"] - b["start_offset_min"] for b in blocks if b["kind"] == "task") / 60.0,
        2,
    )
    break_hours = round(
        sum(b["end_offset_min"] - b["start_offset_min"] for b in blocks if b["kind"] == "break") / 60.0,
        2,
    )

    return {
        "start_clock": format_clock(start_min, 0),
        "window_hours": float(window_hours),
        "sleep_hours": round(sleep_min / 60.0, 2),
        "work_hours": work_hours,
        "break_hours": break_hours,
        "blocks": blocks,
        "unscheduled": unscheduled,
        "all_fit": len(unscheduled) == 0,
    }
