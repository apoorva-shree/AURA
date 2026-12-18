"""Consent-gated memories and explicit user preference management."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.database import (
    clear_session_state,
    get_connection,
    init_db,
    load_session_state,
    save_session_state,
)

PENDING_MEMORY_KEY = "pending_memory"

ALLOWED_PREFERENCE_KEYS = {
    "default_optimizer": ("simulated_annealing", "hill_climbing"),
    "default_available_hours": None,
    "default_seed": None,
}


def set_preference(
    pref_key: str,
    pref_value: str,
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Save or update an explicit application preference (non-personal config)."""
    clean_key = pref_key.strip()
    clean_val = str(pref_value).strip()
    if clean_key not in ALLOWED_PREFERENCE_KEYS:
        raise ValueError(
            f"Unsupported preference key {clean_key!r}. "
            f"Allowed keys: {sorted(ALLOWED_PREFERENCE_KEYS)}"
        )
    allowed_vals = ALLOWED_PREFERENCE_KEYS[clean_key]
    if allowed_vals is not None and clean_val not in allowed_vals:
        raise ValueError(
            f"Invalid value {clean_val!r} for {clean_key!r}; expected one of {allowed_vals}"
        )
    if clean_key == "default_available_hours":
        hours = float(clean_val)
        if hours < 0 or hours > 24:
            raise ValueError("default_available_hours must be between 0 and 24")
    if clean_key == "default_seed":
        seed = int(clean_val)
        if seed < 0:
            raise ValueError("default_seed must be >= 0")

    init_db(db_path)
    updated_at = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO preferences (session_id, pref_key, pref_value, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(session_id, pref_key) DO UPDATE SET
                pref_value = excluded.pref_value,
                updated_at = excluded.updated_at
            """,
            (session_id, clean_key, clean_val, updated_at),
        )
        conn.commit()
    return {"pref_key": clean_key, "pref_value": clean_val, "updated_at": updated_at}


def get_preferences(
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> dict[str, str]:
    """Load all saved preferences for a session."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT pref_key, pref_value FROM preferences WHERE session_id = ? ORDER BY pref_key",
            (session_id,),
        ).fetchall()
    return {row["pref_key"]: row["pref_value"] for row in rows}


def delete_preference(
    pref_key: str,
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> bool:
    """Delete a single preference key for a session."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM preferences WHERE session_id = ? AND pref_key = ?",
            (session_id, pref_key),
        )
        conn.commit()
        return cursor.rowcount > 0


def clear_preferences(
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> None:
    """Delete all preferences for a session."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM preferences WHERE session_id = ?", (session_id,))
        conn.commit()


def propose_memory(
    content: str,
    category: str = "general",
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Stage an unapproved memory proposal in session_state awaiting explicit consent."""
    clean_content = content.strip()
    if not clean_content:
        raise ValueError("Memory content cannot be empty.")
    proposal = {
        "content": clean_content,
        "category": category.strip() or "general",
        "approved": False,
        "proposed_at": datetime.now(timezone.utc).isoformat(),
    }
    save_session_state(
        PENDING_MEMORY_KEY,
        proposal,
        session_id=session_id,
        db_path=db_path,
    )
    return proposal


def get_pending_memory(
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> dict[str, Any] | None:
    """Return any pending unapproved memory proposal for this session."""
    return load_session_state(
        PENDING_MEMORY_KEY, session_id=session_id, db_path=db_path
    )


def discard_pending_memory(
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> None:
    """Discard a pending memory proposal without saving it to memories."""
    clear_session_state(PENDING_MEMORY_KEY, session_id=session_id, db_path=db_path)


def save_consented_memory(
    content: str,
    *,
    consent: bool,
    category: str = "general",
    source: str = "explicit_consent",
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Persist a memory ONLY when ``consent=True``. Raises PermissionError otherwise."""
    if consent is not True:
        raise PermissionError("Cannot save memory without explicit user consent.")

    clean_content = content.strip()
    if not clean_content:
        raise ValueError("Memory content cannot be empty.")

    init_db(db_path)
    created_at = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO memories (session_id, content, category, approved, source, created_at)
            VALUES (?, ?, ?, 1, ?, ?)
            """,
            (
                session_id,
                clean_content,
                category.strip() or "general",
                source,
                created_at,
            ),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM memories WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    clear_session_state(PENDING_MEMORY_KEY, session_id=session_id, db_path=db_path)
    return {
        "id": int(row["id"]),
        "session_id": row["session_id"],
        "content": row["content"],
        "category": row["category"],
        "approved": bool(row["approved"]),
        "source": row["source"],
        "created_at": row["created_at"],
    }


def approve_pending_memory(
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> dict[str, Any] | None:
    """Approve and persist the current pending memory proposal."""
    pending = get_pending_memory(session_id=session_id, db_path=db_path)
    if pending is None:
        return None
    return save_consented_memory(
        pending["content"],
        consent=True,
        category=pending.get("category", "general"),
        source="chat_consent",
        session_id=session_id,
        db_path=db_path,
    )


def list_memories(
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return all approved memories for a session."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, session_id, content, category, approved, source, created_at
            FROM memories
            WHERE session_id = ?
            ORDER BY id DESC
            """,
            (session_id,),
        ).fetchall()
    return [
        {
            "id": int(row["id"]),
            "session_id": row["session_id"],
            "content": row["content"],
            "category": row["category"],
            "approved": bool(row["approved"]),
            "source": row["source"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def delete_memory(
    memory_id: int,
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> bool:
    """Delete an approved memory by id within a session."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM memories WHERE id = ? AND session_id = ?",
            (memory_id, session_id),
        )
        conn.commit()
        return cursor.rowcount > 0


def clear_memories(
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> None:
    """Delete all approved memories and any pending proposal for a session."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM memories WHERE session_id = ?", (session_id,))
        conn.commit()
    clear_session_state(PENDING_MEMORY_KEY, session_id=session_id, db_path=db_path)
