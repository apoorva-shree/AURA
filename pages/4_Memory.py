"""Memory & Preferences page — Dark Purple Theme, top nav, and footer."""

from __future__ import annotations

import html

import streamlit as st

from src.llm.gemini_client import GeminiClient
from src.services.memory_service import (
    approve_pending_memory,
    clear_memories,
    clear_preferences,
    delete_memory,
    discard_pending_memory,
    get_pending_memory,
    get_preferences,
    list_memories,
    save_consented_memory,
    set_preference,
)
from src.services.session_service import is_session_isolation_enabled, resolve_session_id
from src.ui import (
    inject_luminous_theme,
    render_footer,
    render_nav,
    render_page_header,
    render_status_pill,
)


def main() -> None:
    """Render the AURA Memory & Preferences dashboard."""
    st.set_page_config(
        page_title="AURA — Memory & Preferences",
        page_icon="🧠",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_luminous_theme()
    session_id = resolve_session_id(st.session_state)
    llm_status = GeminiClient().status()

    render_nav(active="pages/4_Memory.py", llm_status=llm_status)

    render_page_header(
        kicker="Privacy-First Personalization",
        title="Memory & Preferences",
        subtitle=(
            "Explicit optimizer defaults live separately from personal memories. "
            "Nothing personal is ever saved without your explicit consent."
        ),
    )

    if is_session_isolation_enabled():
        st.info(f"Public demo session isolation active (`{session_id[:16]}...`).")

    pending = get_pending_memory(session_id=session_id)
    if pending is not None:
        st.warning(f"**Pending Memory Proposal (not saved yet):** {pending['content']}")
        pcol1, pcol2 = st.columns(2)
        if pcol1.button("Approve & Save Memory", type="primary", width="stretch"):
            approve_pending_memory(session_id=session_id)
            st.rerun()
        if pcol2.button("Discard Proposal", width="stretch"):
            discard_pending_memory(session_id=session_id)
            st.rerun()

    left, right = st.columns(2)

    with left:
        st.markdown(
            '<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.4rem;">'
            '<h3 style="margin:0;">Application Preferences</h3>'
            + render_status_pill("Non-Personal Config", "violet")
            + "</div>",
            unsafe_allow_html=True,
        )
        prefs = get_preferences(session_id=session_id)
        with st.form("preferences_form"):
            current_opt = prefs.get("default_optimizer", "simulated_annealing")
            default_opt = st.selectbox(
                "Default Schedule Optimizer",
                ["simulated_annealing", "hill_climbing"],
                index=0 if current_opt == "simulated_annealing" else 1,
            )
            default_hours = st.number_input(
                "Default Available Hours",
                min_value=0.0,
                max_value=24.0,
                value=float(prefs.get("default_available_hours", 5.0)),
                step=0.5,
            )
            default_seed = st.number_input(
                "Default Random Seed",
                min_value=0,
                max_value=100000,
                value=int(prefs.get("default_seed", 42)),
                step=1,
            )
            if st.form_submit_button("Save Preferences", type="primary"):
                set_preference("default_optimizer", default_opt, session_id=session_id)
                set_preference(
                    "default_available_hours", f"{default_hours:g}", session_id=session_id
                )
                set_preference("default_seed", str(int(default_seed)), session_id=session_id)
                st.success("Preferences saved.")
                st.rerun()

        if prefs:
            st.json(prefs)
            if st.button("Reset Preferences", width="stretch"):
                clear_preferences(session_id=session_id)
                st.rerun()
        else:
            st.info("No custom preferences saved.")

    with right:
        st.markdown(
            '<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.4rem;">'
            '<h3 style="margin:0;">Add Consented Memory</h3>'
            + render_status_pill("Consent Required", "orchid")
            + "</div>",
            unsafe_allow_html=True,
        )
        with st.form("add_memory_form", clear_on_submit=True):
            mem_text = st.text_area(
                "Memory Note",
                placeholder="e.g., Prefer morning slots for high-priority exams",
            )
            mem_cat = st.selectbox("Category", ["study", "schedule", "general"])
            consent = st.checkbox(
                "I explicitly consent to saving this memory in SQLite",
                value=False,
            )
            if st.form_submit_button("Save Memory", type="primary"):
                if not mem_text.strip():
                    st.error("Please enter a memory note.")
                elif not consent:
                    st.warning("Consent checkbox must be checked before anything is saved.")
                else:
                    save_consented_memory(
                        mem_text,
                        consent=True,
                        category=mem_cat,
                        source="memory_page",
                        session_id=session_id,
                    )
                    st.success("Consented memory saved.")
                    st.rerun()

    st.divider()
    memories = list_memories(session_id=session_id)
    st.subheader(f"Approved Memories Vault ({len(memories)})")
    if not memories:
        st.info("No approved memories stored yet.")
        render_footer()
        return

    for mem in memories:
        cat_pill = render_status_pill(mem["category"], "violet")
        consent_pill = render_status_pill("Consent Verified", "success")
        with st.container(border=True):
            mcol1, mcol2 = st.columns([4.5, 1])
            mcol1.markdown(
                f"""
                <div style="font-weight:500;color:#F5F0FF;margin-bottom:0.35rem;">
                    #{mem['id']} — {html.escape(mem['content'])}
                </div>
                <div style="display:flex;gap:0.45rem;flex-wrap:wrap;align-items:center;">
                    {consent_pill}
                    {cat_pill}
                    <span class="aura-pill">source: {html.escape(mem['source'])}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if mcol2.button("Delete", key=f"del_mem_{mem['id']}", width="stretch"):
                delete_memory(mem["id"], session_id=session_id)
                st.rerun()

    if st.button("Clear All Approved Memories"):
        clear_memories(session_id=session_id)
        st.rerun()

    render_footer()


if __name__ == "__main__":
    main()
