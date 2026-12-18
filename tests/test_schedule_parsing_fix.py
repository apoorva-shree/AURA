"""Regression test for natural-language 24h hourly schedule extraction and planning."""

from __future__ import annotations

import json
from pathlib import Path

from src.agent.assistant import Assistant
from src.llm.gemini_client import GeminiClient

EXACT_PROMPT = (
    "i have an exam tommorow for which i need 8hrs to prep also have to write "
    "2 asignment each would require 2hrs plan next 24hrs for me with hours like "
    "at what time i should do what currently its 11am"
)


class _MockGeminiScheduleClient(GeminiClient):
    def __init__(self) -> None:
        super().__init__(api_key="mock-key", model="gemini-2.5-flash")

    def extract_structured_json(self, prompt: str, system_instruction: str) -> str | None:
        return json.dumps(
            {
                "start_time": "11:00",
                "window_hours": 24,
                "sleep_hours": None,
                "tasks": [
                    {"title": "Exam prep", "duration_hours": 8, "priority": 5, "deadline": None, "category": "exam"},
                    {"title": "Assignment 1", "duration_hours": 2, "priority": 3, "deadline": None, "category": "assignment"},
                    {"title": "Assignment 2", "duration_hours": 2, "priority": 3, "deadline": None, "category": "assignment"},
                ],
                "missing": ["sleep_hours"],
            }
        )


def test_exact_24h_exam_and_two_assignments_schedule(tmp_path: Path) -> None:
    assistant = Assistant(
        gemini_client=_MockGeminiScheduleClient(),
        session_id="sched_fix",
        db_path=tmp_path / "sched_fix.db",
    )
    out = assistant.respond(EXACT_PROMPT)
    trace = out["trace"]

    assert trace["tool"] == "planner.hourly"
    assert trace["validated"] is True
    assert trace["needs_follow_up"] is False
    assert trace["extracted_json"]["start_time"] == "11:00"
    assert trace["extracted_json"]["window_hours"] == 24.0
    assert len(trace["extracted_json"]["tasks"]) == 3

    reply = out["reply"]
    assert "11:00-14:00 | Exam prep" in reply
    assert "Sleep" in reply
    assert "Assignment 1" in reply
    assert "Assignment 2" in reply
    assert "sleep=7h" in reply
