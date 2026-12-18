"""Phase 4 tests for schema validation, safe model rejection, fallback, and flagship demo."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.agent.assistant import Assistant
from src.agent.schemas import (
    ExtractedScheduleRequest,
    ExtractedSearchRequest,
    parse_and_validate_model_json,
)
from src.llm.gemini_client import GeminiClient


class _FakeGeminiClient(GeminiClient):
    """Test double simulating configured Gemini responses without network calls."""

    def __init__(self, responses: list[str | None]) -> None:
        super().__init__(api_key="test-placeholder-key", model="fake-gemini")
        self._responses = list(responses)

    def extract_structured_json(
        self,
        prompt: str,
        system_instruction: str,
    ) -> str | None:
        if not self._responses:
            return None
        return self._responses.pop(0)


def test_schema_validation_rejects_invalid_and_unsafe_outputs() -> None:
    bad_payloads = [
        "",
        "not json at all",
        "__import__('os').system('echo pwned')",
        "[1, 2, 3]",
        json.dumps({"available_hours": -3, "tasks": []}),
        json.dumps({"available_hours": 5, "unexpected_key": "evil"}),
        json.dumps(
            {
                "available_hours": 5,
                "tasks": [
                    {
                        "title": "Exam 1",
                        "duration_hours": 2,
                        "priority": 99,
                        "category": "exam",
                    }
                ],
            }
        ),
        json.dumps(
            {
                "available_hours": 5,
                "tasks": [
                    {
                        "title": "   ",
                        "duration_hours": 1,
                        "priority": 3,
                        "category": "assignment",
                    }
                ],
            }
        ),
    ]
    for payload in bad_payloads:
        parsed, err = parse_and_validate_model_json(payload, ExtractedScheduleRequest)
        assert parsed is None
        assert err is not None

    bad_search, err_s = parse_and_validate_model_json(
        json.dumps(
            {
                "algorithm": "astar",
                "start": "A",
                "goal": "B",
                "edges": [{"source": "A;rm -rf", "target": "B", "cost": 1}],
            }
        ),
        ExtractedSearchRequest,
    )
    assert bad_search is None
    assert err_s is not None


def test_invalid_gemini_output_falls_back_safely(tmp_path: Path) -> None:
    db_file = tmp_path / "rejected.db"
    fake_gemini = _FakeGeminiClient(
        [
            '{"available_hours": -99, "extra_field": "bad", "tasks": []}',
        ]
    )
    assistant = Assistant(gemini_client=fake_gemini, session_id="s1", db_path=db_file)
    out = assistant.respond(
        "I have 4 assignments, 2 exams and 5 hours tomorrow. Make a schedule."
    )
    assert out["trace"]["extraction_source"] == "gemini_rejected_fallback"
    assert out["trace"]["rejection_reason"] is not None
    assert out["trace"]["needs_follow_up"] is True
    assert "still need" in out["reply"].lower()


def test_flagship_demo_offline_followup_flow(tmp_path: Path) -> None:
    db_file = tmp_path / "flagship.db"
    offline_client = GeminiClient(api_key="")
    assistant = Assistant(gemini_client=offline_client, session_id="demo", db_path=db_file)

    # Step 1: Flagship prompt -> asks follow-up for missing durations/deadlines
    turn1 = assistant.respond(
        "I have 4 assignments, 2 exams and 5 hours tomorrow. Make a schedule."
    )
    assert turn1["trace"]["intent"] == "task_schedule"
    assert turn1["trace"]["tool"] == "planner.clarify"
    assert turn1["trace"]["needs_follow_up"] is True
    assert turn1["trace"]["input_summary"]["task_count"] == 6
    assert turn1["trace"]["input_summary"]["available_hours"] == 5.0

    # Step 2: Simulate restart with a fresh Assistant pointing at the same SQLite DB
    restarted_assistant = Assistant(
        gemini_client=offline_client, session_id="demo", db_path=db_file
    )
    turn2 = restarted_assistant.respond(
        "Assignments take 1h priority 3, exams take 2h priority 5 due 4h"
    )
    assert turn2["trace"]["intent"] == "task_schedule"
    assert turn2["trace"]["tool"] == "planner.simulated_annealing"
    assert turn2["trace"]["validated"] is True
    assert turn2["trace"]["needs_follow_up"] is False
    assert "Chosen plan:" in turn2["reply"]
    assert "What did not fit:" in turn2["reply"]
    assert "Time used:** 5h / 5h" in turn2["reply"]


def test_valid_gemini_structured_extraction_works(tmp_path: Path) -> None:
    db_file = tmp_path / "gemini_ok.db"
    valid_json = json.dumps(
        {
            "available_hours": 4.0,
            "tasks": [
                {
                    "title": "Math Exam",
                    "duration_hours": 2.0,
                    "priority": 5,
                    "deadline_hour": 3.0,
                    "category": "exam",
                },
                {
                    "title": "Essay Draft",
                    "duration_hours": 1.5,
                    "priority": 3,
                    "deadline_hour": 4.0,
                    "category": "assignment",
                },
                {
                    "title": "Lab Sheet",
                    "duration_hours": 2.0,
                    "priority": 2,
                    "deadline_hour": None,
                    "category": "assignment",
                },
            ],
            "optimizer": "simulated_annealing",
            "missing_fields": [],
        }
    )
    fake_gemini = _FakeGeminiClient([valid_json])
    assistant = Assistant(gemini_client=fake_gemini, session_id="g1", db_path=db_file)
    out = assistant.respond("Schedule my Math Exam, Essay Draft, and Lab Sheet in 4 hours.")

    assert out["trace"]["extraction_source"] == "gemini_validated"
    assert out["trace"]["llm_used"] is True
    assert out["trace"]["validated"] is True
    assert "Math Exam" in out["reply"]
    assert "What did not fit:" in out["reply"]
