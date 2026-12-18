"""Interactive Plotly network graph view styled for AURA Luminous Intelligence."""

from __future__ import annotations

import math
from collections.abc import Mapping

import plotly.graph_objects as go


def _compute_node_positions(nodes: list[str]) -> dict[str, tuple[float, float]]:
    """Compute deterministic 2D coordinates arranged evenly on a unit circle."""
    if not nodes:
        return {}
    if len(nodes) == 1:
        return {nodes[0]: (0.0, 0.0)}

    positions: dict[str, tuple[float, float]] = {}
    count = len(nodes)
    for idx, node in enumerate(nodes):
        angle = (2.0 * math.pi * idx) / count - (math.pi / 2.0)
        positions[node] = (math.cos(angle), math.sin(angle))
    return positions


def build_graph_figure(
    graph: Mapping[str, Mapping[str, float]],
    path: list[str] | None = None,
    start: str | None = None,
    goal: str | None = None,
    title: str = "Search Graph View",
) -> go.Figure:
    """Render a weighted graph and highlight a discovered path using Plotly."""
    nodes = list(graph.keys())
    for neighbours in graph.values():
        for dst in neighbours:
            if dst not in graph:
                nodes.append(dst)
    ordered_nodes = list(dict.fromkeys(nodes))
    pos = _compute_node_positions(ordered_nodes)

    path_edges: set[tuple[str, str]] = set()
    path_nodes: set[str] = set()
    if path:
        path_nodes.update(path)
        for u, v in zip(path, path[1:]):
            path_edges.add((u, v))

    base_x: list[float | None] = []
    base_y: list[float | None] = []
    hl_x: list[float | None] = []
    hl_y: list[float | None] = []
    label_x: list[float] = []
    label_y: list[float] = []
    label_text: list[str] = []

    seen_label_pairs: set[tuple[str, str]] = set()

    for u, neighbours in graph.items():
        x0, y0 = pos[u]
        for v, weight in neighbours.items():
            x1, y1 = pos[v]
            if (u, v) in path_edges:
                hl_x.extend([x0, x1, None])
                hl_y.extend([y0, y1, None])
            else:
                base_x.extend([x0, x1, None])
                base_y.extend([y0, y1, None])

            reverse_exists = u in graph.get(v, {})
            if reverse_exists and (v, u) in seen_label_pairs:
                offset = 0.065
            elif reverse_exists:
                offset = -0.065
            else:
                offset = 0.0
            seen_label_pairs.add((u, v))

            mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
            dx, dy = x1 - x0, y1 - y0
            length = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / length, dx / length
            label_x.append(mx + offset * nx)
            label_y.append(my + offset * ny)
            label_text.append(f"{float(weight):g}")

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=base_x,
            y=base_y,
            mode="lines",
            line={"width": 1.7, "color": "#2A503C"},
            hoverinfo="none",
            name="Edges",
        )
    )

    if hl_x:
        # Soft outer glow under the active path
        fig.add_trace(
            go.Scatter(
                x=hl_x,
                y=hl_y,
                mode="lines",
                line={"width": 10.0, "color": "rgba(182, 255, 101, 0.20)"},
                hoverinfo="none",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=hl_x,
                y=hl_y,
                mode="lines",
                line={"width": 4.2, "color": "#B6FF65"},
                hoverinfo="none",
                name="Selected Path",
            )
        )

    if label_x:
        fig.add_trace(
            go.Scatter(
                x=label_x,
                y=label_y,
                mode="text",
                text=label_text,
                textfont={"size": 11, "color": "#9BAFA1"},
                hoverinfo="none",
                showlegend=False,
            )
        )

    node_x = [pos[n][0] for n in ordered_nodes]
    node_y = [pos[n][1] for n in ordered_nodes]
    node_colors = []
    node_border_colors = []
    hover_texts = []
    for node in ordered_nodes:
        if node == start:
            node_colors.append("#65DDA0")
            node_border_colors.append("#F2F7F0")
        elif node == goal:
            node_colors.append("#FB7185")
            node_border_colors.append("#F2F7F0")
        elif node in path_nodes:
            node_colors.append("#B6FF65")
            node_border_colors.append("#07130F")
        else:
            node_colors.append("#143125")
            node_border_colors.append("#65DDA0")

        outgoing = ", ".join(
            f"{dst}:{float(w):g}" for dst, w in graph.get(node, {}).items()
        )
        hover_texts.append(f"<b>{node}</b><br>Edges: {outgoing or 'none'}")

    fig.add_trace(
        go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            text=ordered_nodes,
            textposition="top center",
            textfont={"size": 12, "color": "#F2F7F0"},
            hovertext=hover_texts,
            hoverinfo="text",
            marker={
                "size": 25,
                "color": node_colors,
                "line": {"width": 2.2, "color": node_border_colors},
            },
            name="Nodes",
        )
    )

    fig.update_layout(
        title={"text": title, "font": {"color": "#F2F7F0", "size": 15}},
        paper_bgcolor="#0C1E17",
        plot_bgcolor="#07130F",
        font={"color": "#9BAFA1"},
        legend={"bgcolor": "rgba(16, 39, 29, 0.75)", "bordercolor": "#244333", "borderwidth": 1},
        showlegend=True,
        hovermode="closest",
        margin={"l": 20, "r": 20, "t": 52, "b": 20},
        xaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [-1.35, 1.35]},
        yaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [-1.35, 1.35]},
        height=460,
    )
    return fig
