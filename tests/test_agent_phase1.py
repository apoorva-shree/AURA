"""Phase 1 tests for rule-based intent, assistant contract, and missing API key safety."""

from __future__ import annotations

import pytest

from src.agent.assistant import Assistant, respond
from src.agent.intent import classify_intent
from src.llm.gemini_client import GeminiClient


def test_rule_based_intent_classification() -> None:
    assert classify_intent("Find shortest path from Library to Cafeteria") == "shortest_path_astar"
    assert classify_intent("Use BFS from Library to Cafeteria") == "shortest_path_bfs"
    assert classify_intent("Hello, what can you do?") == "help"
    assert classify_intent("Enable voice mode and calendar sync") == "unbuilt_feature"


def test_missing_api_key_does_not_crash(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = GeminiClient(api_key="")
    assert client.is_configured() is False
    assert client.status()["available"] is False
    assert client.generate_text("hello") is None

    assistant = Assistant(gemini_client=client)
    out = assistant.respond("Find shortest path from Library to Cafeteria")
    assert out["trace"]["validated"] is True
    assert "Library -> Lab -> Hostel -> Cafeteria" in out["reply"]


def test_assistant_respond_contract_bfs_vs_astar() -> None:
    astar_out = respond("Find shortest path from Library to Cafeteria")
    assert set(astar_out.keys()) == {"reply", "trace"}
    assert astar_out["trace"]["intent"] == "shortest_path_astar"
    assert astar_out["trace"]["tool"] == "search.astar"
    assert astar_out["trace"]["validated"] is True
    assert "Total cost:** 6" in astar_out["reply"]

    bfs_out = respond("Use BFS to find path from Library to Cafeteria")
    assert bfs_out["trace"]["intent"] == "shortest_path_bfs"
    assert bfs_out["trace"]["tool"] == "search.bfs"
    assert bfs_out["trace"]["validated"] is True
    assert "Library -> Gate -> Cafeteria" in bfs_out["reply"]


def test_inline_graph_extraction_without_eval() -> None:
    out = respond("Find shortest path from A to C using A->B:2, B->C:3, A->C:10")
    assert out["trace"]["validated"] is True
    assert out["trace"]["input_summary"]["graph_source"] == "inline"
    assert "A -> B -> C" in out["reply"]
    assert "Total cost:** 5" in out["reply"]


def test_unbuilt_feature_reported_honestly() -> None:
    out = respond("Turn on voice mode and send email.")
    assert out["trace"]["intent"] == "unbuilt_feature"
    assert out["trace"]["tool"] == "none"
    assert "not built yet" in out["reply"].lower()
