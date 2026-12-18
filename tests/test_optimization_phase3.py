"""Phase 3 tests for Task CRUD, Hill Climbing, Simulated Annealing, and schedule validation."""

from __future__ import annotations

from pathlib import Path

from src.algorithms.optimization import (
    hill_climbing_schedule,
    simulated_annealing_schedule,
    validate_schedule_result,
)
from src.services.task_service import (
    clear_tasks,
    compare_optimizers,
    create_task,
    delete_task,
    list_tasks,
    update_task,
)


def test_task_crud_persists_in_sqlite(tmp_path: Path) -> None:
    db_file = tmp_path / "tasks_test.db"

    t1 = create_task(
        "Algorithms Assignment",
        duration_hours=2.0,
        priority=5,
        deadline_hour=4.0,
        category="assignment",
        db_path=db_file,
    )
    t2 = create_task(
        "DB Exam Prep",
        duration_hours=1.5,
        priority=4,
        deadline_hour=None,
        category="exam",
        db_path=db_file,
    )

    loaded = list_tasks(db_path=db_file)
    assert [t["title"] for t in loaded] == ["Algorithms Assignment", "DB Exam Prep"]

    updated = update_task(
        t1["id"],
        priority=3,
        deadline_hour=None,
        status="done",
        db_path=db_file,
    )
    assert updated is not None
    assert updated["priority"] == 3
    assert updated["deadline_hour"] is None
    assert updated["status"] == "done"

    assert len(list_tasks(status="pending", db_path=db_file)) == 1
    assert delete_task(t2["id"], db_path=db_file) is True
    assert len(list_tasks(db_path=db_file)) == 1

    clear_tasks(db_path=db_file)
    assert list_tasks(db_path=db_file) == []


def test_optimizers_never_exceed_available_hours_or_deadlines() -> None:
    tasks = [
        {"id": 1, "title": "Exam A", "duration_hours": 2.0, "priority": 5, "deadline_hour": 3.0},
        {"id": 2, "title": "Exam B", "duration_hours": 2.0, "priority": 5, "deadline_hour": 5.0},
        {"id": 3, "title": "Assign 1", "duration_hours": 1.5, "priority": 4, "deadline_hour": 4.0},
        {"id": 4, "title": "Assign 2", "duration_hours": 2.5, "priority": 3, "deadline_hour": None},
        {"id": 5, "title": "Assign 3", "duration_hours": 1.0, "priority": 2, "deadline_hour": None},
    ]
    available_hours = 5.0

    for fn in (hill_climbing_schedule, simulated_annealing_schedule):
        res = fn(tasks, available_hours, seed=7)
        assert res["total_hours"] <= available_hours + 1e-9
        for slot in res["scheduled"]:
            assert slot["end_hour"] <= available_hours + 1e-9
            if slot["deadline_hour"] is not None:
                assert slot["end_hour"] <= slot["deadline_hour"] + 1e-9
        ok, msg = validate_schedule_result(tasks, available_hours, res)
        assert ok is True, msg


def test_zero_available_hours_reports_infeasibility_cleanly() -> None:
    tasks = [
        {"id": 1, "title": "Task 1", "duration_hours": 1.0, "priority": 5, "deadline_hour": 2.0},
    ]
    for fn in (hill_climbing_schedule, simulated_annealing_schedule):
        res = fn(tasks, 0.0, seed=1)
        assert res["scheduled"] == []
        assert res["total_hours"] == 0.0
        assert res["all_tasks_fit"] is False
        assert res["deadlines_feasible"] is False
        assert res["infeasibility_reasons"]
        ok, msg = validate_schedule_result(tasks, 0.0, res)
        assert ok is True, msg


def test_conflicting_deadlines_reported_as_infeasible() -> None:
    tasks = [
        {"id": 1, "title": "Paper 1", "duration_hours": 3.0, "priority": 5, "deadline_hour": 4.0},
        {"id": 2, "title": "Paper 2", "duration_hours": 3.0, "priority": 4, "deadline_hour": 4.0},
    ]
    for fn in (hill_climbing_schedule, simulated_annealing_schedule):
        res = fn(tasks, 8.0, seed=12)
        assert res["deadlines_feasible"] is False
        assert res["all_tasks_fit"] is False
        assert len(res["scheduled"]) == 1
        assert len(res["unscheduled"]) == 1
        assert res["infeasibility_reasons"]
        ok, msg = validate_schedule_result(tasks, 8.0, res)
        assert ok is True, msg


def test_seeded_runs_repeat_identically() -> None:
    tasks = [
        {"id": 1, "title": "T1", "duration_hours": 2.0, "priority": 5, "deadline_hour": 3.0},
        {"id": 2, "title": "T2", "duration_hours": 1.5, "priority": 4, "deadline_hour": 4.0},
        {"id": 3, "title": "T3", "duration_hours": 1.0, "priority": 3, "deadline_hour": 5.0},
        {"id": 4, "title": "T4", "duration_hours": 2.0, "priority": 2, "deadline_hour": None},
    ]
    hc1 = hill_climbing_schedule(tasks, 4.5, seed=99)
    hc2 = hill_climbing_schedule(tasks, 4.5, seed=99)
    assert hc1 == hc2

    sa1 = simulated_annealing_schedule(tasks, 4.5, seed=99)
    sa2 = simulated_annealing_schedule(tasks, 4.5, seed=99)
    assert sa1 == sa2


def test_validator_rejects_tampered_schedule() -> None:
    tasks = [
        {"id": 1, "title": "T1", "duration_hours": 3.0, "priority": 5, "deadline_hour": 4.0},
        {"id": 2, "title": "T2", "duration_hours": 3.0, "priority": 4, "deadline_hour": 8.0},
    ]
    res = hill_climbing_schedule(tasks, 5.0, seed=3)

    over_capacity = dict(res)
    over_capacity["scheduled"] = [
        {**tasks[0], "start_hour": 0.0, "end_hour": 3.0},
        {**tasks[1], "start_hour": 3.0, "end_hour": 6.0},
    ]
    over_capacity["unscheduled"] = []
    over_capacity["total_hours"] = 6.0
    ok, _ = validate_schedule_result(tasks, 5.0, over_capacity)
    assert ok is False

    missed_deadline = dict(res)
    missed_deadline["scheduled"] = [
        {**tasks[1], "start_hour": 0.0, "end_hour": 3.0},
        {**tasks[0], "start_hour": 3.0, "end_hour": 6.0},
    ]
    missed_deadline["unscheduled"] = []
    ok, _ = validate_schedule_result(tasks, 8.0, missed_deadline)
    assert ok is False


def test_compare_optimizers_validates_both(tmp_path: Path) -> None:
    db_file = tmp_path / "cmp.db"
    t1 = create_task("A1", 2.0, 5, 3.0, db_path=db_file)
    t2 = create_task("A2", 1.5, 4, 4.0, db_path=db_file)
    t3 = create_task("A3", 2.5, 3, None, db_path=db_file)
    comparison = compare_optimizers([t1, t2, t3], available_hours=4.0, seed=21)
    assert comparison["hill_climbing"]["validated"] is True
    assert comparison["simulated_annealing"]["validated"] is True
