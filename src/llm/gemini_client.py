"""Optional Gemini LLM adapter using the official google-genai SDK."""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv

load_dotenv()

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"


class GeminiClient:
    """Thin, optional wrapper around the Gemini API.

    All algorithm features in AURA work without an API key. When
    ``GEMINI_API_KEY`` is missing or unset, this adapter reports itself as
    unavailable and safely returns ``None`` instead of raising.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        self._api_key = (
            api_key if api_key is not None else os.getenv("GEMINI_API_KEY", "")
        ).strip()
        self.model = (
            model if model is not None else os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
        ).strip() or DEFAULT_GEMINI_MODEL
        self._client: Any = None

    def is_configured(self) -> bool:
        """Return True if a non-empty API key is configured."""
        return bool(self._api_key)

    def status(self) -> dict[str, Any]:
        """Return non-sensitive adapter availability metadata."""
        if not self.is_configured():
            return {
                "available": False,
                "model": self.model,
                "reason": "GEMINI_API_KEY is not set; running in offline deterministic mode.",
            }
        return {
            "available": True,
            "model": self.model,
            "reason": "GEMINI_API_KEY configured.",
        }

    def _get_sdk_client(self) -> Any:
        """Lazily initialize the google-genai Client only when an API key exists."""
        if not self.is_configured():
            return None
        if self._client is None:
            from google import genai

            self._client = genai.Client(api_key=self._api_key)
        return self._client

    def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> str | None:
        """Generate plain text via Gemini, or return None if unavailable/failing."""
        client = self._get_sdk_client()
        if client is None:
            return None

        try:
            config: dict[str, Any] | None = None
            if system_instruction:
                config = {"system_instruction": system_instruction}
            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config,
            )
            text = getattr(response, "text", None)
            return text.strip() if isinstance(text, str) and text.strip() else None
        except Exception:
            # Never leak secrets or crash the assistant when the external API fails.
            return None

    def extract_structured_json(
        self,
        prompt: str,
        system_instruction: str,
    ) -> str | None:
        """Request JSON output from Gemini, returning None if unavailable or failing."""
        client = self._get_sdk_client()
        if client is None:
            return None

        try:
            config = {
                "system_instruction": system_instruction,
                "response_mime_type": "application/json",
                "temperature": 0.0,
            }
            response = client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config,
            )
            text = getattr(response, "text", None)
            return text.strip() if isinstance(text, str) and text.strip() else None
        except Exception:
            return None
