"""SQLite persistence layer for AURA chat history and decision traces."""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

def get_default_db_path() -> Path:
    """Resolve the active SQLite database path from environment or default."""
    return Path(os.getenv("AURA_DB_PATH", "aura.db"))


def _resolve_db_path(db_path: str | Path | None) -> Path:
    return Path(db_path) if db_path is not None else get_default_db_path()


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with row access by column name."""
    path = _resolve_db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str | Path | None = None) -> None:
    """Create the core SQLite tables if they do not already exist."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                trace_json TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_messages_session_id
            ON messages (session_id, id)
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                title TEXT NOT NULL,
                duration_hours REAL NOT NULL CHECK (duration_hours > 0),
                priority INTEGER NOT NULL CHECK (priority BETWEEN 1 AND 5),
                deadline_hour REAL,
                category TEXT NOT NULL DEFAULT 'general',
                status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'done')),
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_tasks_session_id
            ON tasks (session_id, id)
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS session_state (
                session_id TEXT NOT NULL,
                state_key TEXT NOT NULL,
                state_json TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (session_id, state_key)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS preferences (
                session_id TEXT NOT NULL,
                pref_key TEXT NOT NULL,
                pref_value TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (session_id, pref_key)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                content TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'general',
                approved INTEGER NOT NULL DEFAULT 1 CHECK (approved = 1),
                source TEXT NOT NULL DEFAULT 'explicit_consent',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_memories_session_id
            ON memories (session_id, id)
            """
        )
        conn.commit()


def save_message(
    role: str,
    content: str,
    trace: dict[str, Any] | None = None,
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> int:
    """Persist a single chat message and optional decision trace."""
    init_db(db_path)
    trace_json = json.dumps(trace) if trace is not None else None
    created_at = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO messages (session_id, role, content, trace_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (session_id, role, content, trace_json, created_at),
        )
        conn.commit()
        return int(cursor.lastrowid)


def load_messages(
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Load persisted chat messages for a session in chronological order."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, session_id, role, content, trace_json, created_at
            FROM messages
            WHERE session_id = ?
            ORDER BY id ASC
            """,
            (session_id,),
        ).fetchall()

    messages: list[dict[str, Any]] = []
    for row in rows:
        trace = json.loads(row["trace_json"]) if row["trace_json"] else None
        messages.append(
            {
                "id": row["id"],
                "session_id": row["session_id"],
                "role": row["role"],
                "content": row["content"],
                "trace": trace,
                "created_at": row["created_at"],
            }
        )
    return messages


def clear_messages(
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> None:
    """Delete all chat messages for a specific session."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
        conn.commit()


def save_session_state(
    state_key: str,
    state_value: dict[str, Any],
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> None:
    """Persist a JSON state object for a session (used for multi-turn follow-ups)."""
    init_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    payload = json.dumps(state_value)
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO session_state (session_id, state_key, state_json, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(session_id, state_key) DO UPDATE SET
                state_json = excluded.state_json,
                updated_at = excluded.updated_at
            """,
            (session_id, state_key, payload, now),
        )
        conn.commit()


def load_session_state(
    state_key: str,
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> dict[str, Any] | None:
    """Load a persisted JSON state object for a session, or None if absent."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT state_json FROM session_state
            WHERE session_id = ? AND state_key = ?
            """,
            (session_id, state_key),
        ).fetchone()
    if row is None:
        return None
    return dict(json.loads(row["state_json"]))


def clear_session_state(
    state_key: str,
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> None:
    """Delete a persisted state entry for a session."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute(
            "DELETE FROM session_state WHERE session_id = ? AND state_key = ?",
            (session_id, state_key),
        )
        conn.commit()
