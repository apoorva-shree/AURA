"""AURA Streamlit Chat UI (with Decision Trace and Schedule Fallback Form)."""

from __future__ import annotations

from typing import Any

import streamlit as st

from src.agent.assistant import Assistant
from src.database import (
    clear_messages,
    clear_session_state,
    init_db,
    load_messages,
    load_session_state,
    save_message,
)
from src.llm.gemini_client import GeminiClient
from src.services.memory_service import (
    approve_pending_memory,
    discard_pending_memory,
    get_pending_memory,
)
from src.services.session_service import resolve_session_id


def _render_trace(trace: dict[str, Any] | None) -> None:
    """Display the assistant decision trace cleanly under a reply."""
    if not trace:
        return
    badge = "Validated" if trace.get("validated") else "Not validated"
    label = (
        f"Decision Trace | intent: `{trace.get('intent')}` | "
        f"tool: `{trace.get('tool')}` | {badge} | {trace.get('timing_ms', 0)} ms"
    )
    with st.expander(label, expanded=False):
        st.json(trace)


def _render_memory_consent_prompt(
    session_id: str,
    pending_memory: dict[str, Any],
) -> None:
    """Ask explicit user approval before saving any memory."""
    with st.container(border=True):
        st.markdown(
            f"**Memory Consent Required (not saved yet):** `{pending_memory['content']}`"
        )
        col_yes, col_no = st.columns(2)
        if col_yes.button("Approve & Save", key="chat_approve_mem"):
            saved = approve_pending_memory(session_id=session_id)
            if saved is not None:
                save_message(
                    "assistant",
                    f"**Saved memory (consent recorded):** `{saved['content']}` (ID `{saved['id']}`).",
                    trace={
                        "intent": "memory_consent_approve",
                        "tool": "memory.save_consented",
                        "validated": True,
                        "validation_message": "Saved after explicit UI button consent.",
                    },
                    session_id=session_id,
                )
            st.rerun()
        if col_no.button("Discard", key="chat_discard_mem"):
            discard_pending_memory(session_id=session_id)
            save_message(
                "assistant",
                "Discarded the memory proposal. Nothing was saved.",
                trace={
                    "intent": "memory_consent_discard",
                    "tool": "memory.discard_pending",
                    "validated": True,
                    "validation_message": "Discarded without saving.",
                },
                session_id=session_id,
            )
            st.rerun()


def _render_schedule_fallback_form(
    assistant: Assistant,
    pending_draft: dict[str, Any],
    session_id: str,
) -> None:
    """Render an editable fallback form when schedule inputs are incomplete."""
    tasks_draft = pending_draft.get("tasks", [])
    if not tasks_draft:
        return

    with st.expander("Schedule Details Form (Fallback)", expanded=True):
        with st.form("schedule_fallback_form"):
            default_hours = pending_draft.get("available_hours")
            available_hours = st.number_input(
                "Available Hours",
                min_value=0.0,
                max_value=24.0,
                value=5.0 if default_hours is None else float(default_hours),
                step=0.5,
            )
            optimizer = st.selectbox(
                "Optimizer",
                ["simulated_annealing", "hill_climbing"],
                index=0
                if pending_draft.get("optimizer", "simulated_annealing") == "simulated_annealing"
                else 1,
            )

            edited_tasks: list[dict[str, Any]] = []
            for idx, task in enumerate(tasks_draft):
                c1, c2, c3, c4 = st.columns([2.4, 1.1, 1.0, 1.2])
                title = c1.text_input(
                    "Title",
                    value=str(task.get("title", f"Task {idx + 1}")),
                    key=f"fb_title_{idx}",
                )
                default_dur = (
                    float(task["duration_hours"])
                    if task.get("duration_hours") is not None
                    else (2.0 if task.get("category") == "exam" else 1.0)
                )
                duration = c2.number_input(
                    "Hours",
                    min_value=0.25,
                    max_value=24.0,
                    value=default_dur,
                    step=0.25,
                    key=f"fb_dur_{idx}",
                )
                priority = c3.selectbox(
                    "Prio",
                    [1, 2, 3, 4, 5],
                    index=max(0, min(4, int(task.get("priority") or 3) - 1)),
                    key=f"fb_prio_{idx}",
                )
                raw_dl = task.get("deadline_hour")
                deadline = c4.number_input(
                    "Deadline (0=none)",
                    min_value=0.0,
                    max_value=24.0,
                    value=0.0 if raw_dl is None else float(raw_dl),
                    step=0.5,
                    key=f"fb_dl_{idx}",
                )
                edited_tasks.append(
                    {
                        "title": title,
                        "duration_hours": float(duration),
                        "priority": int(priority),
                        "deadline_hour": None if deadline <= 0.0 else float(deadline),
                        "category": task.get("category", "general"),
                    }
                )

            submitted = st.form_submit_button("Optimize Schedule")
            if submitted:
                summary_msg = (
                    f"Submitted schedule form ({len(edited_tasks)} tasks, "
                    f"{available_hours:g}h available)"
                )
                save_message("user", summary_msg, session_id=session_id)
                response = assistant.respond_from_schedule_form(
                    available_hours=float(available_hours),
                    tasks=edited_tasks,
                    optimizer=optimizer,
                )
                save_message(
                    "assistant",
                    response["reply"],
                    trace=response["trace"],
                    session_id=session_id,
                )
                st.rerun()


def main() -> None:
    """Render the AURA Streamlit chat interface."""
    st.set_page_config(page_title="AURA — AI Reasoning Assistant", page_icon="🧭", layout="wide")
    init_db()
    session_id = resolve_session_id(st.session_state)

    gemini_client = GeminiClient()
    assistant = Assistant(gemini_client=gemini_client, session_id=session_id)
    llm_status = gemini_client.status()

    with st.sidebar:
        st.title("AURA")
        st.caption("Autonomous Understanding & Reasoning Assistant")
        st.divider()

        st.subheader("Runtime Status")
        if llm_status["available"]:
            st.success(f"Gemini enabled ({llm_status['model']})")
        else:
            st.info("Offline mode (no API key required for algorithms)")

        st.subheader("Try These Examples")
        st.code(
            "I have 4 assignments, 2 exams and 5 hours tomorrow. Make a schedule.",
            language=None,
        )
        st.code("Find shortest path from Library to Cafeteria", language=None)
        st.code("Use BFS to find path from Library to Cafeteria", language=None)

        st.divider()
        if st.button("Clear chat history", use_container_width=True):
            clear_messages(session_id=session_id)
            clear_session_state("pending_schedule", session_id=session_id)
            discard_pending_memory(session_id=session_id)
            st.rerun()

    st.header("AURA Chat")
    st.caption(
        "Requests are routed to deterministic Python AI algorithms, checked by an "
        "independent validator, and saved in SQLite."
    )

    history = load_messages(session_id=session_id)
    for msg in history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                _render_trace(msg.get("trace"))

    pending_memory = get_pending_memory(session_id=session_id)
    if pending_memory is not None:
        _render_memory_consent_prompt(session_id, pending_memory)

    pending_draft = load_session_state("pending_schedule", session_id=session_id)
    if pending_draft is not None:
        _render_schedule_fallback_form(assistant, pending_draft, session_id)

    prompt = st.chat_input(
        "Ask AURA to plan your schedule or find a shortest path..."
    )
    if prompt:
        save_message("user", prompt, session_id=session_id)
        with st.chat_message("user"):
            st.markdown(prompt)

        response = assistant.respond(prompt)
        save_message(
            "assistant",
            response["reply"],
            trace=response["trace"],
            session_id=session_id,
        )
        with st.chat_message("assistant"):
            st.markdown(response["reply"])
            _render_trace(response["trace"])
        st.rerun()


if __name__ == "__main__":
    main()
