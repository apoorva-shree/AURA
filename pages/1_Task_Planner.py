"""Task Planner page — Dark Purple Theme, top nav, Controls expander, and footer."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from src.llm.gemini_client import GeminiClient
from src.services.memory_service import get_preferences
from src.services.session_service import resolve_session_id
from src.services.task_service import (
    clear_tasks,
    compare_optimizers,
    create_task,
    delete_task,
    list_tasks,
    optimize_tasks,
    seed_sample_tasks,
    update_task,
)
from src.ui import (
    inject_luminous_theme,
    render_footer,
    render_nav,
    render_page_header,
    render_status_pill,
)
from src.visualization.schedule_view import (
    build_convergence_figure,
    build_schedule_timeline_figure,
)


def _priority_badge(priority: int) -> str:
    if priority >= 5:
        return render_status_pill(f"P{priority} Critical", "orchid")
    if priority == 4:
        return render_status_pill(f"P{priority} High", "violet")
    if priority == 3:
        return render_status_pill(f"P{priority} Medium", "warn")
    return render_status_pill(f"P{priority} Low", "default")


def _render_optimization_panel(label: str, outcome: dict[str, Any]) -> None:
    res = outcome["result"]
    st.subheader(label)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "Scheduled",
        f"{len(res['scheduled'])} / {len(res['scheduled']) + len(res['unscheduled'])}",
    )
    c2.metric("Hours Used", f"{res['total_hours']:g} / {res['available_hours']:g}h")
    c3.metric("Fitness", f"{res['fitness']:.2f}")
    c4.metric("Validation", "Passed" if outcome["validated"] else "Failed")

    if not res["deadlines_feasible"] or not res["all_tasks_fit"]:
        st.warning(
            "**Constraint / Capacity Notice:** Not all tasks or deadlines can fit.\n\n"
            + "\n".join(f"- {reason}" for reason in res["infeasibility_reasons"])
        )

    fig = build_schedule_timeline_figure(
        res["scheduled"],
        res["available_hours"],
        title=f"{label} Schedule ({outcome['timing_ms']} ms)",
    )
    st.plotly_chart(fig, width="stretch")

    if res["scheduled"]:
        with st.expander("Why this schedule was chosen (Slot Breakdown)", expanded=False):
            for slot in res["scheduled"]:
                dl = (
                    f"due {slot['deadline_hour']:g}h"
                    if slot.get("deadline_hour") is not None
                    else "no deadline"
                )
                st.markdown(
                    f"- `{slot['start_hour']:g}h - {slot['end_hour']:g}h` · "
                    f"**{slot['title']}** ({slot['duration_hours']:g}h, P{slot['priority']}, {dl})"
                )

    if res["unscheduled"]:
        with st.expander(f"Unscheduled Tasks ({len(res['unscheduled'])})", expanded=True):
            for item in res["unscheduled"]:
                st.write(
                    f"- **{item['title']}** ({item['duration_hours']:g}h, P{item['priority']}): "
                    f"{item.get('reason', 'Did not fit')}"
                )


def main() -> None:
    """Render the AURA Task Planner page."""
    st.set_page_config(
        page_title="AURA — Task Planner",
        page_icon="📅",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_luminous_theme()
    session_id = resolve_session_id(st.session_state)
    llm_status = GeminiClient().status()

    prefs = get_preferences(session_id=session_id)
    default_hours = float(prefs.get("default_available_hours", 5.0))
    default_opt_idx = 1 if prefs.get("default_optimizer") == "hill_climbing" else 0
    default_seed = int(prefs.get("default_seed", 42))

    render_nav(active="pages/1_Task_Planner.py", llm_status=llm_status)

    render_page_header(
        kicker="Constrained Optimization",
        title="Task Planner",
        subtitle=(
            "Manage your study backlog in SQLite and optimize schedules with seeded Hill Climbing "
            "and Simulated Annealing under strict hour and deadline constraints."
        ),
    )

    with st.expander("Controls", expanded=True):
        c_hr, c_opt, c_seed, c_load, c_clr = st.columns([1.1, 1.5, 1.0, 1.1, 1.1], vertical_alignment="bottom")
        with c_hr:
            available_hours = st.number_input(
                "Available Hours",
                min_value=0.0,
                max_value=24.0,
                value=default_hours,
                step=0.5,
            )
        with c_opt:
            optimizer_choice = st.selectbox(
                "Optimizer",
                ["Simulated Annealing", "Hill Climbing", "Compare Both"],
                index=default_opt_idx,
            )
        with c_seed:
            seed = st.number_input(
                "Random Seed", min_value=0, max_value=100000, value=default_seed, step=1
            )
        with c_load:
            if st.button("Load Sample Tasks", width="stretch"):
                seed_sample_tasks(session_id=session_id)
                st.rerun()
        with c_clr:
            if st.button("Clear All Tasks", width="stretch"):
                clear_tasks(session_id=session_id)
                st.rerun()

    with st.expander("Add New Task", expanded=True):
        with st.form("add_task_form", clear_on_submit=True):
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                title = st.text_input("Task Title", placeholder="e.g., Algorithms Assignment 1")
            with col2:
                duration_hours = st.number_input(
                    "Duration (h)", min_value=0.25, max_value=24.0, value=1.5, step=0.25
                )
            with col3:
                priority = st.slider("Priority", min_value=1, max_value=5, value=4)

            col4, col5, col6 = st.columns([1, 1, 2])
            with col4:
                has_deadline = st.checkbox("Has Deadline", value=True)
            with col5:
                deadline_hour = st.number_input(
                    "Deadline (hour)",
                    min_value=0.25,
                    max_value=24.0,
                    value=4.0,
                    step=0.5,
                    disabled=not has_deadline,
                )
            with col6:
                category = st.selectbox("Category", ["assignment", "exam", "study", "general"])

            submitted = st.form_submit_button("Add Task", type="primary")
            if submitted:
                if not title.strip():
                    st.error("Please enter a task title.")
                else:
                    create_task(
                        title=title,
                        duration_hours=float(duration_hours),
                        priority=int(priority),
                        deadline_hour=float(deadline_hour) if has_deadline else None,
                        category=category,
                        session_id=session_id,
                    )
                    st.rerun()

    tasks = list_tasks(session_id=session_id)
    st.subheader(f"Task Backlog ({len(tasks)})")

    if not tasks:
        st.info("No tasks yet. Add tasks above or click **Load Sample Tasks** in Controls.")
        render_footer()
        return

    for task in tasks:
        deadline_label = (
            f"Due {task['deadline_hour']:g}h" if task["deadline_hour"] is not None else "No deadline"
        )
        status_pill = (
            render_status_pill("Done", "success")
            if task["status"] == "done"
            else render_status_pill("Pending", "violet")
        )
        prio_pill = _priority_badge(int(task["priority"]))
        cat_pill = render_status_pill(task["category"].title(), "default")

        with st.container(border=True):
            tcol1, tcol2, tcol3, tcol4 = st.columns([3.3, 1.1, 1.1, 0.9])
            tcol1.markdown(
                f"""
                <div style="font-weight:600;font-size:0.98rem;color:#F5F0FF;margin-bottom:0.3rem;">
                    {html.escape(task['title'])}
                </div>
                <div style="display:flex;gap:0.4rem;flex-wrap:wrap;align-items:center;">
                    {prio_pill}
                    {cat_pill}
                    {status_pill}
                    <span class="aura-pill">{task['duration_hours']:g}h · {html.escape(deadline_label)}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            new_prio = tcol2.selectbox(
                "Priority",
                [1, 2, 3, 4, 5],
                index=task["priority"] - 1,
                key=f"prio_{task['id']}",
                label_visibility="collapsed",
            )
            if new_prio != task["priority"]:
                update_task(task["id"], priority=new_prio, session_id=session_id)
                st.rerun()

            toggle_label = "Mark Done" if task["status"] == "pending" else "Reopen"
            if tcol3.button(toggle_label, key=f"toggle_{task['id']}", width="stretch"):
                next_status = "done" if task["status"] == "pending" else "pending"
                update_task(task["id"], status=next_status, session_id=session_id)
                st.rerun()

            if tcol4.button("Delete", key=f"del_{task['id']}", width="stretch"):
                delete_task(task["id"], session_id=session_id)
                st.rerun()

    pending_tasks = [t for t in tasks if t["status"] == "pending"]
    if not pending_tasks:
        st.info("All tasks are marked done. Reopen or add a pending task to optimize a schedule.")
        render_footer()
        return

    st.divider()
    if optimizer_choice == "Compare Both":
        both = compare_optimizers(pending_tasks, float(available_hours), seed=int(seed))
        left, right = st.columns(2)
        with left:
            _render_optimization_panel("Hill Climbing", both["hill_climbing"])
        with right:
            _render_optimization_panel("Simulated Annealing", both["simulated_annealing"])

        conv_fig = build_convergence_figure(
            {
                "Hill Climbing": both["hill_climbing"]["result"]["history"],
                "Simulated Annealing": both["simulated_annealing"]["result"]["history"],
            }
        )
        st.plotly_chart(conv_fig, width="stretch")
    elif optimizer_choice == "Hill Climbing":
        hc = optimize_tasks(
            pending_tasks, float(available_hours), algorithm="hill_climbing", seed=int(seed)
        )
        _render_optimization_panel("Hill Climbing", hc)
        st.plotly_chart(
            build_convergence_figure({"Hill Climbing": hc["result"]["history"]}),
            width="stretch",
        )
    else:
        sa = optimize_tasks(
            pending_tasks,
            float(available_hours),
            algorithm="simulated_annealing",
            seed=int(seed),
        )
        _render_optimization_panel("Simulated Annealing", sa)
        st.plotly_chart(
            build_convergence_figure({"Simulated Annealing": sa["result"]["history"]}),
            width="stretch",
        )

    render_footer()


if __name__ == "__main__":
    main()
