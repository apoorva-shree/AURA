"""Task CRUD and optimization orchestration service."""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.algorithms.optimization import (
    hill_climbing_schedule,
    simulated_annealing_schedule,
    validate_schedule_result,
)
from src.database import get_connection, init_db

_UNSET = object()


def _row_to_task(row: Any) -> dict[str, Any]:
    return {
        "id": int(row["id"]),
        "session_id": row["session_id"],
        "title": row["title"],
        "duration_hours": float(row["duration_hours"]),
        "priority": int(row["priority"]),
        "deadline_hour": None if row["deadline_hour"] is None else float(row["deadline_hour"]),
        "category": row["category"],
        "status": row["status"],
        "created_at": row["created_at"],
    }


def create_task(
    title: str,
    duration_hours: float,
    priority: int = 3,
    deadline_hour: float | None = None,
    category: str = "general",
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Create and persist a new task in SQLite."""
    clean_title = title.strip()
    if not clean_title:
        raise ValueError("Task title cannot be empty.")
    if duration_hours <= 0:
        raise ValueError("duration_hours must be > 0.")
    if priority < 1 or priority > 5:
        raise ValueError("priority must be between 1 and 5.")
    if deadline_hour is not None and deadline_hour < 0:
        raise ValueError("deadline_hour must be >= 0.")

    init_db(db_path)
    created_at = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO tasks (
                session_id, title, duration_hours, priority, deadline_hour,
                category, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
            """,
            (
                session_id,
                clean_title,
                float(duration_hours),
                int(priority),
                None if deadline_hour is None else float(deadline_hour),
                category.strip() or "general",
                created_at,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return _row_to_task(row)


def list_tasks(
    session_id: str = "default",
    status: str | None = None,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """List tasks for a session, optionally filtered by status."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        if status is not None:
            rows = conn.execute(
                """
                SELECT * FROM tasks
                WHERE session_id = ? AND status = ?
                ORDER BY id ASC
                """,
                (session_id, status),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM tasks
                WHERE session_id = ?
                ORDER BY id ASC
                """,
                (session_id,),
            ).fetchall()
    return [_row_to_task(row) for row in rows]


def update_task(
    task_id: int,
    *,
    title: str | None = None,
    duration_hours: float | None = None,
    priority: int | None = None,
    deadline_hour: float | None | object = _UNSET,
    category: str | None = None,
    status: str | None = None,
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> dict[str, Any] | None:
    """Update fields of an existing task and return the updated record."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        existing = conn.execute(
            "SELECT * FROM tasks WHERE id = ? AND session_id = ?",
            (task_id, session_id),
        ).fetchone()
        if existing is None:
            return None

        new_title = existing["title"] if title is None else title.strip()
        if not new_title:
            raise ValueError("Task title cannot be empty.")

        new_duration = (
            float(existing["duration_hours"])
            if duration_hours is None
            else float(duration_hours)
        )
        if new_duration <= 0:
            raise ValueError("duration_hours must be > 0.")

        new_priority = int(existing["priority"]) if priority is None else int(priority)
        if new_priority < 1 or new_priority > 5:
            raise ValueError("priority must be between 1 and 5.")

        if deadline_hour is _UNSET:
            new_deadline = existing["deadline_hour"]
        elif deadline_hour is None:
            new_deadline = None
        else:
            new_deadline = float(deadline_hour)
            if new_deadline < 0:
                raise ValueError("deadline_hour must be >= 0.")

        new_category = (
            existing["category"] if category is None else (category.strip() or "general")
        )
        new_status = existing["status"] if status is None else status
        if new_status not in ("pending", "done"):
            raise ValueError("status must be 'pending' or 'done'.")

        conn.execute(
            """
            UPDATE tasks
            SET title = ?, duration_hours = ?, priority = ?, deadline_hour = ?,
                category = ?, status = ?
            WHERE id = ? AND session_id = ?
            """,
            (
                new_title,
                new_duration,
                new_priority,
                new_deadline,
                new_category,
                new_status,
                task_id,
                session_id,
            ),
        )
        conn.commit()
        updated = conn.execute(
            "SELECT * FROM tasks WHERE id = ? AND session_id = ?",
            (task_id, session_id),
        ).fetchone()
        return _row_to_task(updated)


def delete_task(
    task_id: int,
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> bool:
    """Delete a task by id within a session. Returns True if a row was deleted."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM tasks WHERE id = ? AND session_id = ?",
            (task_id, session_id),
        )
        conn.commit()
        return cursor.rowcount > 0


def clear_tasks(
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> None:
    """Delete all tasks for a session."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM tasks WHERE session_id = ?", (session_id,))
        conn.commit()


def seed_sample_tasks(
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Insert a sample set of assignments and exam prep tasks."""
    samples = [
        ("Algorithms Exam Prep", 2.0, 5, 3.0, "exam"),
        ("DBMS Exam Revision", 1.5, 5, 5.0, "exam"),
        ("AI Lab Assignment", 1.5, 4, 4.0, "assignment"),
        ("OS Problem Set", 1.0, 3, 5.0, "assignment"),
        ("Networks Reading", 1.0, 2, None, "assignment"),
        ("Code Cleanup & Notes", 1.0, 1, None, "assignment"),
    ]
    created = []
    for title, dur, prio, deadline, cat in samples:
        created.append(
            create_task(
                title=title,
                duration_hours=dur,
                priority=prio,
                deadline_hour=deadline,
                category=cat,
                session_id=session_id,
                db_path=db_path,
            )
        )
    return created


def optimize_tasks(
    tasks: Sequence[Mapping[str, Any]],
    available_hours: float,
    algorithm: str = "simulated_annealing",
    seed: int = 42,
) -> dict[str, Any]:
    """Run the selected optimization algorithm and independently validate its schedule."""
    t0 = time.perf_counter()
    if algorithm == "hill_climbing":
        result = hill_climbing_schedule(tasks, available_hours, seed=seed)
    elif algorithm == "simulated_annealing":
        result = simulated_annealing_schedule(tasks, available_hours, seed=seed)
    else:
        raise ValueError(f"Unsupported optimization algorithm: {algorithm!r}")

    timing_ms = round((time.perf_counter() - t0) * 1000, 3)
    validated, validation_message = validate_schedule_result(
        tasks, available_hours, result
    )
    return {
        "algorithm": algorithm,
        "result": result,
        "validated": validated,
        "validation_message": validation_message,
        "timing_ms": timing_ms,
    }


def compare_optimizers(
    tasks: Sequence[Mapping[str, Any]],
    available_hours: float,
    seed: int = 42,
) -> dict[str, Any]:
    """Run both Hill Climbing and Simulated Annealing on the same inputs and seed."""
    return {
        "hill_climbing": optimize_tasks(
            tasks, available_hours, algorithm="hill_climbing", seed=seed
        ),
        "simulated_annealing": optimize_tasks(
            tasks, available_hours, algorithm="simulated_annealing", seed=seed
        ),
    }
