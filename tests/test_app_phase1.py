"""Phase 1 smoke test for the Streamlit chat UI (app.py)."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def test_app_path_request_and_restart_persistence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_file = tmp_path / "ui_test.db"
    monkeypatch.setenv("AURA_DB_PATH", str(db_file))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    at = AppTest.from_file(APP_PATH).run()
    assert not at.exception

    at.chat_input[0].set_value("Find shortest path from Library to Cafeteria").run()
    assert not at.exception
    assert len(at.chat_message) == 2
    assert "Library -> Lab -> Hostel -> Cafeteria" in at.chat_message[1].markdown[0].value

    # Simulate a fresh Streamlit restart pointing at the same SQLite database.
    restarted = AppTest.from_file(APP_PATH).run()
    assert not restarted.exception
    assert len(restarted.chat_message) == 2
    assert "Library -> Lab -> Hostel -> Cafeteria" in restarted.chat_message[1].markdown[0].value
