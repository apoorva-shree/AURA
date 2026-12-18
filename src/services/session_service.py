"""Per-session storage isolation helper for local vs public-demo deployments."""

from __future__ import annotations

import os
import uuid
from collections.abc import MutableMapping
from typing import Any


def is_session_isolation_enabled() -> bool:
    """Return True when deployed demo session isolation is enabled."""
    flag = os.getenv("AURA_DEMO_ISOLATE_SESSIONS", "").strip().lower()
    return flag in {"1", "true", "yes", "on"}


def resolve_session_id(session_state: MutableMapping[str, Any] | None = None) -> str:
    """Resolve the active SQLite session_id.

    - Locally (default): returns ``"default"`` so chat, tasks, and consented
      memories survive Streamlit restarts.
    - Public deployed demo (``AURA_DEMO_ISOLATE_SESSIONS=true``): generates a
      unique per-visitor UUID stored in ``st.session_state`` so visitors never
      share chat history, tasks, preferences, or memories.
    """
    if not is_session_isolation_enabled():
        return "default"

    if session_state is None:
        return f"anon-{uuid.uuid4().hex}"

    existing = session_state.get("aura_session_id")
    if isinstance(existing, str) and existing:
        return existing

    new_id = f"visitor-{uuid.uuid4().hex}"
    session_state["aura_session_id"] = new_id
    return new_id
