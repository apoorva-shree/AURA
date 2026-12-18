"""Phase 7 UI smoke tests for the Memory & Preferences page and chat consent buttons."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"
MEMORY_PATH = Path(__file__).resolve().parent.parent / "pages" / "4_Memory.py"


def test_memory_page_consent_and_delete_controls(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_file = tmp_path / "memory_ui.db"
    monkeypatch.setenv("AURA_DB_PATH", str(db_file))
    monkeypatch.delenv("AURA_DEMO_ISOLATE_SESSIONS", raising=False)

    at = AppTest.from_file(MEMORY_PATH, default_timeout=10).run()
    assert not at.exception

    # Submitting without checking consent checkbox must NOT save anything.
    at.text_area[0].set_value("Should not save without consent")
    save_btn = next(b for b in at.button if b.label == "Save Memory")
    save_btn.click().run()
    assert not at.exception
    assert any("consent checkbox" in w.value.lower() for w in at.warning)

    # Now check consent checkbox and submit -> memory appears with Delete button.
    at.text_area[0].set_value("Prefer morning study slots")
    at.checkbox[0].check()
    save_btn = next(b for b in at.button if b.label == "Save Memory")
    save_btn.click().run()
    assert not at.exception
    assert any("Prefer morning study slots" in m.value for m in at.markdown)

    del_btn = next(b for b in at.button if b.label == "Delete")
    del_btn.click().run()
    assert not at.exception
    assert not any("Prefer morning study slots" in m.value for m in at.markdown)


def test_chat_memory_consent_buttons_work(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_file = tmp_path / "chat_memory_ui.db"
    monkeypatch.setenv("AURA_DB_PATH", str(db_file))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("AURA_DEMO_ISOLATE_SESSIONS", raising=False)

    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    at.chat_input[0].set_value("Remember that I study best at 7 AM").run()
    assert not at.exception

    approve_btn = next(b for b in at.button if b.label == "Approve & Save")
    approve_btn.click().run()
    assert not at.exception
    assert any("Saved memory (consent recorded)" in m.markdown[0].value for m in at.chat_message)
