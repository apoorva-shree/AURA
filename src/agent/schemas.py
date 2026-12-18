"""Strict Pydantic schemas and safe JSON validation for LLM extraction."""

from __future__ import annotations

import json
import math
import re
from typing import Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

T = TypeVar("T", bound=BaseModel)

_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)
_SAFE_NODE_RE = re.compile(r"^[A-Za-z0-9_ ]{1,40}$")


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=False)


class ExtractedTaskItem(_StrictModel):
    """Schema for a single extracted task."""

    title: str = Field(..., min_length=1, max_length=120)
    duration_hours: float | None = Field(default=None)
    priority: int | None = Field(default=None, ge=1, le=5)
    deadline_hour: float | None = Field(default=None)
    deadline: float | str | None = Field(default=None)
    category: Literal["assignment", "exam", "study", "general"] = "general"

    @field_validator("title")
    @classmethod
    def _clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Task title must be non-empty")
        return cleaned

    @field_validator("duration_hours")
    @classmethod
    def _check_duration(cls, value: float | None) -> float | None:
        if value is None:
            return None
        if not math.isfinite(value) or value <= 0 or value > 24:
            raise ValueError("duration_hours must be finite and in (0, 24]")
        return float(value)

    @field_validator("deadline_hour")
    @classmethod
    def _check_deadline(cls, value: float | None) -> float | None:
        if value is None:
            return None
        if not math.isfinite(value) or value < 0 or value > 24:
            raise ValueError("deadline_hour must be finite and in [0, 24]")
        return float(value)

    @field_validator("deadline")
    @classmethod
    def _check_deadline_alias(cls, value: float | str | None) -> float | str | None:
        if value is None:
            return None
        if isinstance(value, (int, float)):
            if not math.isfinite(value) or value < 0 or value > 48:
                raise ValueError("deadline must be finite and in [0, 48]")
            return float(value)
        cleaned = str(value).strip()
        return cleaned or None


class ExtractedScheduleRequest(_StrictModel):
    """Schema for extracted task-planning requests."""

    start_time: str | None = Field(default=None, max_length=20)
    window_hours: float | None = Field(default=None)
    sleep_hours: float | None = Field(default=None)
    available_hours: float | None = Field(default=None)
    tasks: list[ExtractedTaskItem] = Field(default_factory=list, max_length=25)
    assignment_count: int | None = Field(default=None, ge=0, le=20)
    exam_count: int | None = Field(default=None, ge=0, le=20)
    optimizer: Literal["simulated_annealing", "hill_climbing"] = "simulated_annealing"
    missing_fields: list[str] = Field(default_factory=list, max_length=20)
    missing: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("available_hours", "window_hours")
    @classmethod
    def _check_available_hours(cls, value: float | None) -> float | None:
        if value is None:
            return None
        if not math.isfinite(value) or value < 0 or value > 48:
            raise ValueError("hours must be finite and in [0, 48]")
        return float(value)

    @field_validator("sleep_hours")
    @classmethod
    def _check_sleep_hours(cls, value: float | None) -> float | None:
        if value is None:
            return None
        if not math.isfinite(value) or value < 0 or value > 16:
            raise ValueError("sleep_hours must be finite and in [0, 16]")
        return float(value)


class ExtractedSearchEdge(_StrictModel):
    """Schema for an extracted weighted directed edge."""

    source: str = Field(..., min_length=1, max_length=40)
    target: str = Field(..., min_length=1, max_length=40)
    cost: float = Field(..., ge=0)

    @field_validator("source", "target")
    @classmethod
    def _check_node(cls, value: str) -> str:
        cleaned = value.strip()
        if not _SAFE_NODE_RE.match(cleaned):
            raise ValueError(f"Invalid node name: {value!r}")
        return cleaned

    @field_validator("cost")
    @classmethod
    def _check_cost(cls, value: float) -> float:
        if not math.isfinite(value) or value < 0:
            raise ValueError("Edge cost must be finite and >= 0")
        return float(value)


class ExtractedSearchRequest(_StrictModel):
    """Schema for extracted graph-search requests."""

    algorithm: Literal["bfs", "astar", "dfs", "ids", "dstar_lite"] = "astar"
    start: str | None = Field(default=None, max_length=40)
    goal: str | None = Field(default=None, max_length=40)
    edges: list[ExtractedSearchEdge] = Field(default_factory=list, max_length=50)


def parse_and_validate_model_json(
    raw_text: str,
    schema_cls: type[T],
) -> tuple[T | None, str | None]:
    """Safely parse JSON text and validate against a fixed Pydantic schema.

    Never uses ``eval()`` or ``exec()``. Returns ``(model, None)`` on success,
    or ``(None, error_message)`` if the JSON or schema validation fails.
    """
    if not isinstance(raw_text, str) or not raw_text.strip():
        return None, "Model output was empty."

    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = _CODE_FENCE_RE.sub("", cleaned).strip()

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        return None, f"Invalid JSON from model: {exc.msg}"

    if not isinstance(parsed, dict):
        return None, "Model output JSON must be an object."

    try:
        validated = schema_cls.model_validate(parsed)
    except ValidationError as exc:
        first_err = exc.errors()[0] if exc.errors() else {"msg": str(exc)}
        return None, f"Schema validation failed: {first_err.get('msg', str(exc))}"

    return validated, None
