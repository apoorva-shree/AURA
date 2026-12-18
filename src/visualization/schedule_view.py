"""Plotly charts for task schedules and optimization convergence (Luminous theme)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import plotly.graph_objects as go


def build_schedule_timeline_figure(
    scheduled: Sequence[Mapping[str, Any]],
    available_hours: float,
    title: str = "Optimized Schedule Timeline",
) -> go.Figure:
    """Render scheduled tasks as a horizontal timeline bounded by available hours."""
    fig = go.Figure()

    if not scheduled:
        fig.update_layout(
            title={"text": title, "font": {"color": "#F2F7F0", "size": 15}},
            paper_bgcolor="#0C1E17",
            plot_bgcolor="#07130F",
            font={"color": "#9BAFA1"},
            xaxis_title="Hours",
            xaxis={"range": [0, max(float(available_hours), 1.0)], "gridcolor": "#1A3527"},
            yaxis={"gridcolor": "#1A3527"},
            height=260,
        )
        return fig

    ordered = list(reversed(scheduled))
    titles = [str(item["title"]) for item in ordered]
    bases = [float(item["start_hour"]) for item in ordered]
    widths = [float(item["duration_hours"]) for item in ordered]
    priorities = [int(item["priority"]) for item in ordered]
    hover_text = [
        (
            f"<b>{item['title']}</b><br>"
            f"Window: {item['start_hour']:g}h - {item['end_hour']:g}h<br>"
            f"Duration: {item['duration_hours']:g}h | Priority: P{item['priority']}<br>"
            f"Deadline: {item['deadline_hour'] if item['deadline_hour'] is not None else 'None'}"
        )
        for item in ordered
    ]

    fig.add_trace(
        go.Bar(
            y=titles,
            x=widths,
            base=bases,
            orientation="h",
            marker={
                "color": priorities,
                "colorscale": [
                    [0.0, "#1E4D38"],
                    [0.5, "#65DDA0"],
                    [1.0, "#B6FF65"],
                ],
                "cmin": 1,
                "cmax": 5,
                "line": {"width": 1.2, "color": "#07130F"},
            },
            text=[f"P{p} ({w:g}h)" for p, w in zip(priorities, widths)],
            textposition="inside",
            textfont={"color": "#07130F", "size": 12},
            hovertext=hover_text,
            hoverinfo="text",
            name="Scheduled Slot",
        )
    )

    deadline_x = [
        float(item["deadline_hour"])
        for item in ordered
        if item.get("deadline_hour") is not None
    ]
    deadline_y = [
        str(item["title"])
        for item in ordered
        if item.get("deadline_hour") is not None
    ]
    if deadline_x:
        fig.add_trace(
            go.Scatter(
                x=deadline_x,
                y=deadline_y,
                mode="markers",
                marker={"symbol": "diamond", "size": 12, "color": "#FB7185", "line": {"width": 1, "color": "#F2F7F0"}},
                name="Deadline",
            )
        )

    max_x = max(
        [float(available_hours), 1.0]
        + [float(item["end_hour"]) for item in ordered]
        + deadline_x
    )
    fig.add_vline(
        x=float(available_hours),
        line_dash="dash",
        line_color="#FBBF24",
        annotation_text=f"Budget ({available_hours:g}h)",
        annotation_position="top left",
        annotation_font_color="#FBBF24",
    )

    fig.update_layout(
        title={"text": title, "font": {"color": "#F2F7F0", "size": 15}},
        paper_bgcolor="#0C1E17",
        plot_bgcolor="#07130F",
        font={"color": "#9BAFA1"},
        legend={"bgcolor": "rgba(16, 39, 29, 0.75)", "bordercolor": "#244333", "borderwidth": 1},
        xaxis_title="Hour",
        xaxis={"range": [0, max_x * 1.08], "gridcolor": "#1A3527", "zerolinecolor": "#244333"},
        yaxis={"gridcolor": "#1A3527"},
        barmode="overlay",
        margin={"l": 20, "r": 20, "t": 50, "b": 30},
        height=max(280, 60 * len(ordered) + 120),
    )
    return fig


def build_convergence_figure(
    histories: Mapping[str, Sequence[float]],
    title: str = "Optimizer Fitness Convergence",
) -> go.Figure:
    """Plot fitness-over-iteration curves for one or more optimizers."""
    colors = ["#B6FF65", "#65DDA0", "#38BDF8"]
    fig = go.Figure()
    for idx, (label, series) in enumerate(histories.items()):
        fig.add_trace(
            go.Scatter(
                x=list(range(len(series))),
                y=list(series),
                mode="lines+markers",
                line={"width": 2.6, "color": colors[idx % len(colors)]},
                marker={"size": 6},
                name=label,
            )
        )

    fig.update_layout(
        title={"text": title, "font": {"color": "#F2F7F0", "size": 15}},
        paper_bgcolor="#0C1E17",
        plot_bgcolor="#07130F",
        font={"color": "#9BAFA1"},
        legend={"bgcolor": "rgba(16, 39, 29, 0.75)", "bordercolor": "#244333", "borderwidth": 1},
        xaxis_title="Iteration",
        yaxis_title="Fitness Score",
        xaxis={"gridcolor": "#1A3527", "zerolinecolor": "#244333"},
        yaxis={"gridcolor": "#1A3527", "zerolinecolor": "#244333"},
        margin={"l": 20, "r": 20, "t": 45, "b": 30},
        height=320,
    )
    return fig
