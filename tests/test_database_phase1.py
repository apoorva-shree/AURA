"""Phase 1 tests for SQLite persistence across restarts."""

from __future__ import annotations

from pathlib import Path

from src.database import clear_messages, init_db, load_messages, save_message


def test_chat_history_survives_restart(tmp_path: Path) -> None:
    db_file = tmp_path / "aura_test.db"
    init_db(db_file)

    trace = {
        "intent": "shortest_path_astar",
        "tool": "search.astar",
        "validated": True,
        "timing_ms": 0.42,
    }
    save_message("user", "Find shortest path from Library to Cafeteria", db_path=db_file)
    save_message(
        "assistant",
        "Path found: Library -> Lab -> Hostel -> Cafeteria",
        trace=trace,
        db_path=db_file,
    )

    # Simulate restart by loading from the same SQLite path without in-memory state.
    reloaded = load_messages(db_path=db_file)
    assert len(reloaded) == 2
    assert reloaded[0]["role"] == "user"
    assert "Library" in reloaded[0]["content"]
    assert reloaded[1]["role"] == "assistant"
    assert reloaded[1]["trace"] == trace


def test_sessions_are_isolated_and_clearable(tmp_path: Path) -> None:
    db_file = tmp_path / "aura_sessions.db"
    save_message("user", "Session A msg", session_id="sess_a", db_path=db_file)
    save_message("user", "Session B msg", session_id="sess_b", db_path=db_file)

    assert len(load_messages(session_id="sess_a", db_path=db_file)) == 1
    assert len(load_messages(session_id="sess_b", db_path=db_file)) == 1

    clear_messages(session_id="sess_a", db_path=db_file)
    assert load_messages(session_id="sess_a", db_path=db_file) == []
    assert len(load_messages(session_id="sess_b", db_path=db_file)) == 1
