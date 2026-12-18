"""Phase 7 tests for consent-gated memory, preferences, deletion, and session isolation."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.agent.assistant import Assistant
from src.services.memory_service import (
    clear_memories,
    delete_memory,
    delete_preference,
    get_pending_memory,
    get_preferences,
    list_memories,
    save_consented_memory,
    set_preference,
)
from src.services.session_service import resolve_session_id


def test_nothing_personal_saved_without_consent(tmp_path: Path) -> None:
    db_file = tmp_path / "memory_consent.db"
    assistant = Assistant(session_id="u1", db_path=db_file)

    # Normal chat containing personal facts must NEVER auto-save to memories.
    assistant.respond("Hi, my name is Apoorv and I live in Bengaluru.")
    assert list_memories(session_id="u1", db_path=db_file) == []

    # Direct service call without consent=True must raise PermissionError.
    with pytest.raises(PermissionError):
        save_consented_memory(
            "User lives in Bengaluru",
            consent=False,
            session_id="u1",
            db_path=db_file,
        )
    assert list_memories(session_id="u1", db_path=db_file) == []

    # Even an explicit "Remember that..." prompt must stage a proposal and NOT save yet.
    propose_out = assistant.respond("Remember that I prefer morning study sessions.")
    assert propose_out["trace"]["needs_memory_consent"] is True
    assert list_memories(session_id="u1", db_path=db_file) == []
    assert get_pending_memory(session_id="u1", db_path=db_file) is not None

    # Discarding must leave memories empty.
    discard_out = assistant.respond("cancel")
    assert discard_out["trace"]["intent"] == "memory_consent_discard"
    assert list_memories(session_id="u1", db_path=db_file) == []
    assert get_pending_memory(session_id="u1", db_path=db_file) is None


def test_consented_memory_save_view_and_delete(tmp_path: Path) -> None:
    db_file = tmp_path / "memory_crud.db"
    assistant = Assistant(session_id="u2", db_path=db_file)

    assistant.respond("Remember that my DBMS exam is on Friday.")
    assert list_memories(session_id="u2", db_path=db_file) == []

    approve_out = assistant.respond("yes, save")
    assert approve_out["trace"]["intent"] == "memory_consent_approve"

    memories = list_memories(session_id="u2", db_path=db_file)
    assert len(memories) == 1
    mem_id = memories[0]["id"]
    assert "DBMS exam is on Friday" in memories[0]["content"]

    list_out = assistant.respond("Show my memories")
    assert "DBMS exam is on Friday" in list_out["reply"]

    del_out = assistant.respond(f"Delete memory {mem_id}")
    assert f"Deleted memory `{mem_id}`" in del_out["reply"]
    assert list_memories(session_id="u2", db_path=db_file) == []

    # Direct add + clear_memories check
    m = save_consented_memory("Test note", consent=True, session_id="u2", db_path=db_file)
    assert delete_memory(m["id"], session_id="u2", db_path=db_file) is True
    save_consented_memory("Another note", consent=True, session_id="u2", db_path=db_file)
    clear_memories(session_id="u2", db_path=db_file)
    assert list_memories(session_id="u2", db_path=db_file) == []


def test_preferences_crud_and_session_isolation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_file = tmp_path / "isolation.db"
    set_preference("default_optimizer", "hill_climbing", session_id="visitor_a", db_path=db_file)
    save_consented_memory("Visitor A secret", consent=True, session_id="visitor_a", db_path=db_file)

    assert get_preferences(session_id="visitor_a", db_path=db_file)["default_optimizer"] == "hill_climbing"
    assert get_preferences(session_id="visitor_b", db_path=db_file) == {}
    assert list_memories(session_id="visitor_b", db_path=db_file) == []

    assert delete_preference("default_optimizer", session_id="visitor_a", db_path=db_file) is True
    assert get_preferences(session_id="visitor_a", db_path=db_file) == {}

    # Public demo isolation mode gives distinct visitors distinct session IDs.
    monkeypatch.setenv("AURA_DEMO_ISOLATE_SESSIONS", "true")
    state_a: dict[str, str] = {}
    state_b: dict[str, str] = {}
    sid_a = resolve_session_id(state_a)
    sid_b = resolve_session_id(state_b)
    assert sid_a != sid_b
    assert resolve_session_id(state_a) == sid_a
