"""Plotly charts for task schedules and optimization convergence."""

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
            title=title,
            xaxis_title="Hours",
            xaxis={"range": [0, max(float(available_hours), 1.0)]},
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
            f"{item['title']}<br>"
            f"Window: {item['start_hour']:g}h - {item['end_hour']:g}h<br>"
            f"Duration: {item['duration_hours']:g}h | Priority: {item['priority']}<br>"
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
                "colorscale": "Blues",
                "cmin": 1,
                "cmax": 5,
                "line": {"width": 1, "color": "#1e3a8a"},
            },
            text=[f"P{p} ({w:g}h)" for p, w in zip(priorities, widths)],
            textposition="inside",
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
                marker={"symbol": "diamond", "size": 11, "color": "#dc2626"},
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
        line_color="#dc2626",
        annotation_text=f"Budget ({available_hours:g}h)",
        annotation_position="top left",
    )

    fig.update_layout(
        title=title,
        xaxis_title="Hour",
        xaxis={"range": [0, max_x * 1.08]},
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
    fig = go.Figure()
    for label, series in histories.items():
        fig.add_trace(
            go.Scatter(
                x=list(range(len(series))),
                y=list(series),
                mode="lines+markers",
                name=label,
            )
        )

    fig.update_layout(
        title=title,
        xaxis_title="Iteration",
        yaxis_title="Fitness Score",
        margin={"l": 20, "r": 20, "t": 45, "b": 30},
        height=320,
    )
    return fig
