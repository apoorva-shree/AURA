"""AURA Chat page — Dark Purple Theme, top nav, Controls expander, and footer."""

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
from src.ui import (
    inject_luminous_theme,
    render_chat_hero,
    render_footer,
    render_nav,
    render_status_pill,
)

_QUICK_PROMPTS = [
    (
        "Schedule 24h Study",
        "i have an exam tommorow for which i need 8hrs to prep also have to write 2 asignment each would require 2hrs plan next 24hrs for me with hours like at what time i should do what currently its 11am",
    ),
    ("Shortest Path (A*)", "Find shortest path from Library to Cafeteria"),
    ("Fewest Hops (BFS)", "Use BFS to find path from Library to Cafeteria"),
    ("Alarm Bayes Net", "Run Bayesian network Alarm inference"),
]


def _render_trace(trace: dict[str, Any] | None) -> None:
    """Display the assistant decision trace cleanly under a reply."""
    if not trace:
        return
    validated = bool(trace.get("validated"))
    badge_txt = "Validated" if validated else "Not validated"
    pill_variant = "success" if validated else "warn"
    st.markdown(
        render_status_pill(badge_txt, pill_variant)
        + f' <span style="color:#B7A8E6;font-size:0.78rem;margin-left:0.4rem;">'
        f"intent: <code>{trace.get('intent')}</code> · tool: <code>{trace.get('tool')}</code> · "
        f"{trace.get('timing_ms', 0)} ms</span>",
        unsafe_allow_html=True,
    )
    label = (
        f"Decision Trace | intent: `{trace.get('intent')}` | "
        f"tool: `{trace.get('tool')}` | {badge_txt} | {trace.get('timing_ms', 0)} ms"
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
        if col_yes.button("Approve & Save", key="chat_approve_mem", type="primary", width="stretch"):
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
        if col_no.button("Discard", key="chat_discard_mem", width="stretch"):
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
    tasks_draft = pending_draft.get("tasks") or [
        {"title": "Study Task 1", "duration_hours": 2.0, "priority": 4, "deadline_hour": None, "category": "study"}
    ]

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

            submitted = st.form_submit_button("Optimize Schedule", type="primary")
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


def _submit_chat_turn(
    assistant: Assistant,
    prompt_text: str,
    session_id: str,
) -> None:
    """Persist user turn, compute validated response, save trace, and rerun."""
    save_message("user", prompt_text, session_id=session_id)
    with st.chat_message("user"):
        st.markdown(prompt_text)

    with st.chat_message("assistant"):
        with st.spinner("AURA is routing, computing & validating..."):
            response = assistant.respond(prompt_text)
        st.markdown(response["reply"])
        _render_trace(response["trace"])

    save_message(
        "assistant",
        response["reply"],
        trace=response["trace"],
        session_id=session_id,
    )
    st.rerun()


def main() -> None:
    """Render the AURA Chat interface."""
    st.set_page_config(
        page_title="AURA — Chat",
        page_icon="💬",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_luminous_theme()
    init_db()
    session_id = resolve_session_id(st.session_state)

    gemini_client = GeminiClient()
    assistant = Assistant(gemini_client=gemini_client, session_id=session_id)
    llm_status = gemini_client.status()

    render_nav(active="pages/0_AURA_Chat.py", llm_status=llm_status)

    with st.expander("Controls", expanded=True):
        c1, c2 = st.columns([3.5, 1.2], vertical_alignment="bottom")
        with c1:
            st.markdown("**Try these examples**")
            ex1, ex2, ex3 = st.columns(3)
            ex1.code("Find shortest path from Library to Cafeteria", language=None)
            ex2.code("Use BFS to find path from Library to Cafeteria", language=None)
            ex3.code("Run Wumpus World simulation", language=None)
        with c2:
            if st.button("Clear chat history", width="stretch"):
                clear_messages(session_id=session_id)
                clear_session_state("pending_schedule", session_id=session_id)
                discard_pending_memory(session_id=session_id)
                st.rerun()

    render_chat_hero(llm_available=bool(llm_status.get("available")))

    history = load_messages(session_id=session_id)
    if not history:
        st.markdown(
            '<div style="font-size:0.82rem;color:#B7A8E6;margin-bottom:0.5rem;">Try a starter prompt:</div>',
            unsafe_allow_html=True,
        )
        qcols = st.columns(len(_QUICK_PROMPTS))
        for col, (btn_label, starter_text) in zip(qcols, _QUICK_PROMPTS):
            if col.button(btn_label, key=f"starter_{btn_label}", width="stretch"):
                _submit_chat_turn(assistant, starter_text, session_id)
    else:
        for msg in history:
            avatar = "✨" if msg["role"] == "assistant" else "🧑‍💻"
            with st.chat_message(msg["role"], avatar=avatar):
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
        "Ask AURA to plan your schedule, solve a puzzle, or find a shortest path..."
    )
    if prompt:
        _submit_chat_turn(assistant, prompt, session_id)

    render_footer()


if __name__ == "__main__":
    main()
