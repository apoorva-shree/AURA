"""Phase 3 smoke tests for the Task Planner Streamlit page."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

PLANNER_PATH = (
    Path(__file__).resolve().parent.parent / "pages" / "1_Task_Planner.py"
)


def test_task_planner_page_crud_and_optimization(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_file = tmp_path / "planner_ui.db"
    monkeypatch.setenv("AURA_DB_PATH", str(db_file))

    at = AppTest.from_file(PLANNER_PATH).run()
    assert not at.exception

    # Click "Load Sample Tasks" in the sidebar.
    load_btn = next(b for b in at.button if b.label == "Load Sample Tasks")
    load_btn.click().run()
    assert not at.exception
    assert len(at.metric) == 4
    assert at.metric[3].value == "Passed"

    # Switch optimizer to Compare Both and verify both panels validate.
    at.sidebar.selectbox[0].set_value("Compare Both").run()
    assert not at.exception
    assert len(at.metric) == 8
    assert at.metric[3].value == "Passed"
    assert at.metric[7].value == "Passed"
