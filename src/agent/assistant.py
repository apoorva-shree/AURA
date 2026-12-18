"""Top-level assistant interface matching AURA's shared respond() contract."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.agent.intent import classify_intent
from src.agent.orchestrator import execute_schedule_plan, orchestrate_request
from src.llm.gemini_client import GeminiClient


class Assistant:
    """Coordinates intent classification, extraction, orchestration, and validation."""

    def __init__(
        self,
        gemini_client: GeminiClient | None = None,
        session_id: str = "default",
        db_path: str | Path | None = None,
    ) -> None:
        self.gemini_client = gemini_client if gemini_client is not None else GeminiClient()
        self.session_id = session_id
        self.db_path = db_path

    def respond(self, text: str) -> dict[str, Any]:
        """Process a user request and return ``{"reply": str, "trace": dict}``."""
        intent = classify_intent(text)
        return orchestrate_request(
            text,
            intent,
            gemini_client=self.gemini_client,
            session_id=self.session_id,
            db_path=self.db_path,
        )

    def respond_from_schedule_form(
        self,
        available_hours: float,
        tasks: list[dict[str, Any]],
        optimizer: str = "simulated_annealing",
    ) -> dict[str, Any]:
        """Complete a pending schedule request from UI fallback form values."""
        return execute_schedule_plan(
            available_hours=available_hours,
            tasks=tasks,
            optimizer=optimizer,
            extraction_source="form_fallback",
            session_id=self.session_id,
            db_path=self.db_path,
        )


def respond(text: str) -> dict[str, Any]:
    """Module-level helper implementing ``assistant.respond(text) -> {reply, trace}``."""
    return Assistant().respond(text)
