"""Phase 4 UI smoke test for chat follow-up and fallback form in app.py."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def test_chat_flagship_followup_and_fallback_form(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_file = tmp_path / "chat_phase4.db"
    monkeypatch.setenv("AURA_DB_PATH", str(db_file))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    at = AppTest.from_file(APP_PATH).run()
    assert not at.exception

    at.chat_input[0].set_value(
        "I have 4 assignments, 2 exams and 5 hours tomorrow. Make a schedule."
    ).run()
    assert not at.exception
    assert len(at.chat_message) == 2
    assert "still need" in at.chat_message[1].markdown[0].value.lower()

    # Fallback form should now be rendered with an "Optimize Schedule" button.
    submit_btn = next(b for b in at.button if b.label == "Optimize Schedule")
    submit_btn.click().run()
    assert not at.exception
    assert len(at.chat_message) == 4
    assert "Chosen plan:" in at.chat_message[3].markdown[0].value
    assert "What did not fit:" in at.chat_message[3].markdown[0].value
