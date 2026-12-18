"""AI Playground page — Dark Purple Theme, top nav, Controls expander, and footer."""

from __future__ import annotations

import streamlit as st

from src.llm.gemini_client import GeminiClient
from src.services.puzzle_service import (
    EIGHT_PUZZLE_PRESETS,
    WUMPUS_PRESETS,
    run_eight_puzzle,
    run_hanoi,
    run_wumpus,
)
from src.services.search_playground_service import (
    PLAYGROUND_PRESETS,
    SEARCH_ALGORITHMS,
    parse_custom_graph_or_default,
    run_dstar_replan_comparison,
    run_playground_search,
)
from src.ui import (
    inject_luminous_theme,
    render_algorithm_explanation,
    render_footer,
    render_nav,
    render_page_header,
)
from src.visualization.graph_view import build_graph_figure


def _render_graph_search_mode(
    selected_preset: str,
    raw_edges: str,
) -> None:
    if selected_preset == "Custom Inline Graph":
        parsed = parse_custom_graph_or_default(raw_edges)
        if parsed is None:
            st.error("Could not parse custom edges. Use format like `A->B:2, B->C:3`.")
            return
        active_graph = parsed
    else:
        active_graph = PLAYGROUND_PRESETS[selected_preset]

    nodes = sorted(active_graph.keys())
    default_goal_idx = len(nodes) - 1 if len(nodes) > 1 else 0

    col_ctrl1, col_ctrl2, col_ctrl3 = st.columns(3)
    with col_ctrl1:
        algorithm_label = st.selectbox("Algorithm", list(SEARCH_ALGORITHMS.keys()))
    with col_ctrl2:
        start_node = st.selectbox("Start Node", nodes, index=0)
    with col_ctrl3:
        goal_node = st.selectbox("Goal Node", nodes, index=default_goal_idx)

    render_algorithm_explanation(algorithm_label, badge_text="Graph Search")

    outcome = run_playground_search(active_graph, algorithm_label, start_node, goal_node)
    res = outcome["result"]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Path Found", "Yes" if res["path"] is not None else "No")
    m2.metric("Total Cost", f"{res['cost']:g}" if res["cost"] is not None else "N/A")
    m3.metric("Nodes Expanded", str(res["expanded"]))
    m4.metric("Validation", "Passed" if outcome["validated"] else "Failed")

    if res["path"] is not None:
        st.info(f"**Path:** `{' -> '.join(res['path'])}` | **Time:** {outcome['timing_ms']} ms")
    else:
        st.warning(f"No path from `{start_node}` to `{goal_node}`. ({outcome['validation_message']})")

    fig = build_graph_figure(
        active_graph,
        path=res["path"],
        start=start_node,
        goal=goal_node,
        title=f"{algorithm_label}: {start_node} -> {goal_node}",
    )
    st.plotly_chart(fig, width="stretch")

    st.divider()
    st.subheader("Dynamic Edge Update: D* Lite Replan vs Fresh A*")
    st.caption(
        "Modify or block an edge below to observe D* Lite repairing the shortest path "
        "and verify that its cost matches a fresh A* run."
    )

    directed_edges = [
        (u, v, cost)
        for u, neighbours in active_graph.items()
        for v, cost in neighbours.items()
    ]

    if directed_edges:
        edge_labels = [f"{u} -> {v} (cost {cost:g})" for u, v, cost in directed_edges]
        dcol1, dcol2, dcol3 = st.columns([2, 1, 1])
        with dcol1:
            edge_idx = st.selectbox(
                "Edge to Update",
                range(len(directed_edges)),
                format_func=lambda idx: edge_labels[idx],
            )
        edge_u, edge_v, current_cost = directed_edges[edge_idx]
        with dcol2:
            block_edge = st.checkbox("Block edge (set cost = inf)", value=False)
        with dcol3:
            new_edge_cost = st.number_input(
                "New Edge Cost",
                min_value=0.0,
                value=float(current_cost) + 10.0,
                step=1.0,
                disabled=block_edge,
            )

        cmp = run_dstar_replan_comparison(
            active_graph,
            start_node,
            goal_node,
            edge_u,
            edge_v,
            None if block_edge else float(new_edge_cost),
        )

        c_left, c_right = st.columns(2)
        with c_left:
            st.markdown("**D* Lite Replan**")
            d_res = cmp["dstar_replanned"]
            st.write(
                f"Path: `{' -> '.join(d_res['path']) if d_res['path'] else 'None'}` | "
                f"Cost: `{d_res['cost']}` | Expanded: `{d_res['expanded']}` | "
                f"Validated: `{cmp['dstar_validated']}`"
            )
        with c_right:
            st.markdown("**Fresh A* Baseline**")
            a_res = cmp["fresh_astar"]
            st.write(
                f"Path: `{' -> '.join(a_res['path']) if a_res['path'] else 'None'}` | "
                f"Cost: `{a_res['cost']}` | Expanded: `{a_res['expanded']}` | "
                f"Validated: `{cmp['astar_validated']}`"
            )

        if cmp["costs_match"]:
            st.success("D* Lite replanned optimal cost matches the fresh A* shortest-path run.")
        else:
            st.error("Mismatch between D* Lite replan cost and fresh A* cost!")

        replan_fig = build_graph_figure(
            cmp["updated_graph"],
            path=cmp["dstar_replanned"]["path"],
            start=start_node,
            goal=goal_node,
            title=f"After Updating Edge {edge_u} -> {edge_v}",
        )
        st.plotly_chart(replan_fig, width="stretch")
    else:
        st.info("Selected graph has no directed edges to update.")


def _render_eight_puzzle_board(state: list[int]) -> None:
    """Render a clean 3x3 dark-purple tile board."""
    cells = []
    for val in state:
        if val == 0:
            cells.append(
                '<div style="background:#02010a;border:1px dashed rgba(139,92,246,0.45);border-radius:10px;'
                'height:56px;display:flex;align-items:center;justify-content:center;color:#B7A8E6;">·</div>'
            )
        else:
            cells.append(
                f'<div style="background:rgba(18,10,46,0.92);border:1px solid #8B5CF6;border-radius:10px;'
                f'height:56px;display:flex;align-items:center;justify-content:center;'
                f'font-weight:700;font-size:1.15rem;color:#C084FC;box-shadow:0 0 12px rgba(139,92,246,0.28);">{val}</div>'
            )
    st.markdown(
        '<div style="display:grid;grid-template-columns:repeat(3,64px);gap:8px;margin:0.5rem 0 1rem 0;">'
        + "".join(cells)
        + "</div>",
        unsafe_allow_html=True,
    )


def _render_eight_puzzle_mode() -> None:
    render_algorithm_explanation("8-Puzzle (A*)", badge_text="Heuristic Search")

    preset_label = st.selectbox("Board Preset", list(EIGHT_PUZZLE_PRESETS.keys()))
    raw_board = st.text_input(
        "Board (9 space-separated digits 0..8, where 0 is blank)",
        value=" ".join(str(x) for x in EIGHT_PUZZLE_PRESETS[preset_label]),
    )
    try:
        tokens = [int(t) for t in raw_board.replace(",", " ").split()]
        outcome = run_eight_puzzle(tokens)
    except ValueError as exc:
        st.error(f"Invalid 8-puzzle input: {exc}")
        return

    res = outcome["result"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Solvable", "Yes" if res["solvable"] else "No")
    c2.metric("Moves", str(res["steps"]) if res["steps"] is not None else "N/A")
    c3.metric("Expanded", str(res["expanded"]))
    c4.metric("Validation", "Passed" if outcome["validated"] else "Failed")

    _render_eight_puzzle_board(res["initial"])

    if not res["solvable"]:
        st.warning(res["reason"])
    else:
        st.success(f"{res['reason']} ({outcome['timing_ms']} ms)")
        st.write("**Moves:**", ", ".join(res["moves"]) if res["moves"] else "None")
        if res["states"]:
            with st.expander("Step-by-step Board States", expanded=False):
                for idx, state in enumerate(res["states"]):
                    grid = f"{state[0:3]}\n{state[3:6]}\n{state[6:9]}"
                    st.text(f"Step {idx}:\n{grid}")


def _render_hanoi_mode() -> None:
    render_algorithm_explanation("Towers of Hanoi", badge_text="Recursion")

    n_disks = st.slider("Number of Disks", min_value=1, max_value=10, value=3)
    outcome = run_hanoi(n_disks)
    res = outcome["result"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Move Count", str(res["move_count"]))
    c2.metric("Optimal Formula (2^n - 1)", str(res["expected_moves"]))
    c3.metric("Validation", "Passed" if outcome["validated"] else "Failed")

    st.info(f"Verified {res['move_count']} moves in {outcome['timing_ms']} ms.")
    st.dataframe(res["moves"][:64], width="stretch")
    if len(res["moves"]) > 64:
        st.caption(f"Showing first 64 of {len(res['moves'])} moves.")


def _render_wumpus_mode() -> None:
    render_algorithm_explanation("Wumpus World", badge_text="Knowledge Agent")

    preset_name = st.selectbox("World Layout", list(WUMPUS_PRESETS.keys()))
    cfg = WUMPUS_PRESETS[preset_name]
    outcome = run_wumpus(
        size=cfg["size"],
        pits=cfg["pits"],
        wumpus=cfg["wumpus"],
        gold=cfg["gold"],
    )
    res = outcome["result"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Outcome", str(res["outcome"]))
    c2.metric("Gold Grabbed", "Yes" if res["has_gold"] else "No")
    c3.metric("Steps", str(res["total_steps"]))
    c4.metric("Validation", "Passed" if outcome["validated"] else "Failed")

    st.write(f"**Safe cells deduced:** `{res['safe_discovered']}`")
    st.dataframe(res["steps"], width="stretch")


def main() -> None:
    """Render the AURA AI Playground."""
    st.set_page_config(
        page_title="AURA — AI Playground",
        page_icon="🕸️",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_luminous_theme()
    llm_status = GeminiClient().status()

    render_nav(active="pages/2_AI_Playground.py", llm_status=llm_status)

    render_page_header(
        kicker="Interactive AI Sandbox",
        title="AI Playground",
        subtitle=(
            "Explore search algorithms and classical AI puzzles with dynamic step-by-step "
            "explanations, graph visualizations, and independent validation."
        ),
    )

    with st.expander("Controls", expanded=True):
        mode = st.radio(
            "Playground Mode",
            ["Graph Search", "8-Puzzle (A*)", "Towers of Hanoi", "Wumpus World"],
            horizontal=True,
        )
        preset_names = list(PLAYGROUND_PRESETS.keys()) + ["Custom Inline Graph"]
        selected_preset = PLAYGROUND_PRESETS and preset_names[0]
        raw_edges = "A->B:2, B->C:3, C->A:1, A->C:10"
        if mode == "Graph Search":
            selected_preset = st.selectbox("Graph Preset", preset_names)
            if selected_preset == "Custom Inline Graph":
                raw_edges = st.text_area(
                    "Edges (e.g. A->B:2, B->C:3, A->C:10)",
                    value=raw_edges,
                )

    if mode == "Graph Search":
        _render_graph_search_mode(selected_preset, raw_edges)
    elif mode == "8-Puzzle (A*)":
        _render_eight_puzzle_mode()
    elif mode == "Towers of Hanoi":
        _render_hanoi_mode()
    else:
        _render_wumpus_mode()

    render_footer()


if __name__ == "__main__":
    main()
