"""Plotly charts for Bayesian networks, Gaussian Mixture EM, and HMM inference (Luminous theme)."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
import plotly.graph_objects as go


def build_bn_posterior_figure(
    distribution: Mapping[Any, float],
    query_var: str,
) -> go.Figure:
    """Plot a discrete posterior probability distribution."""
    labels = [str(k) for k in distribution.keys()]
    probs = [float(v) for v in distribution.values()]

    fig = go.Figure(
        go.Bar(
            x=labels,
            y=probs,
            text=[f"{p:.4f}" for p in probs],
            textposition="auto",
            textfont={"color": "#07130F"},
            marker_color=["#B6FF65", "#65DDA0"][: len(labels)],
            marker_line={"width": 1.2, "color": "#07130F"},
        )
    )
    fig.update_layout(
        title={"text": f"Posterior Distribution P({query_var} | evidence)", "font": {"color": "#F2F7F0", "size": 15}},
        paper_bgcolor="#0C1E17",
        plot_bgcolor="#07130F",
        font={"color": "#9BAFA1"},
        xaxis_title=query_var,
        yaxis_title="Probability",
        xaxis={"gridcolor": "#1A3527"},
        yaxis={"range": [0, 1.08], "gridcolor": "#1A3527", "zerolinecolor": "#244333"},
        height=320,
        margin={"l": 20, "r": 20, "t": 45, "b": 30},
    )
    return fig


def build_gmm_density_figure(
    data: Sequence[float],
    gmm_result: Mapping[str, Any],
) -> go.Figure:
    """Plot data histogram alongside fitted component and total mixture densities."""
    arr = np.asarray(list(data), dtype=float)
    x_min = float(arr.min()) - 1.5
    x_max = float(arr.max()) + 1.5
    grid = np.linspace(x_min, x_max, 250)

    fig = go.Figure()
    fig.add_trace(
        go.Histogram(
            x=arr,
            histnorm="probability density",
            name="Data",
            marker={"color": "rgba(101, 221, 160, 0.35)", "line": {"color": "#65DDA0", "width": 1}},
            nbinsx=min(20, max(6, len(arr))),
        )
    )

    comp_colors = ["#65DDA0", "#38BDF8", "#FBBF24", "#FB7185"]
    total_pdf = np.zeros_like(grid)
    for idx, (w, mu, var) in enumerate(
        zip(gmm_result["weights"], gmm_result["means"], gmm_result["variances"]),
        start=1,
    ):
        pdf = (
            float(w)
            / math.sqrt(2.0 * math.pi * float(var))
            * np.exp(-0.5 * ((grid - float(mu)) ** 2) / float(var))
        )
        total_pdf += pdf
        fig.add_trace(
            go.Scatter(
                x=grid,
                y=pdf,
                mode="lines",
                line={"dash": "dash", "width": 2, "color": comp_colors[(idx - 1) % len(comp_colors)]},
                name=f"Component {idx} (w={w:.2f}, μ={mu:.2f})",
            )
        )

    fig.add_trace(
        go.Scatter(
            x=grid,
            y=total_pdf,
            mode="lines",
            line={"width": 3.2, "color": "#B6FF65"},
            name="Total Mixture PDF",
        )
    )
    fig.update_layout(
        title={"text": "1D Gaussian Mixture Fit", "font": {"color": "#F2F7F0", "size": 15}},
        paper_bgcolor="#0C1E17",
        plot_bgcolor="#07130F",
        font={"color": "#9BAFA1"},
        legend={"bgcolor": "rgba(16, 39, 29, 0.75)", "bordercolor": "#244333", "borderwidth": 1},
        xaxis_title="Value",
        yaxis_title="Density",
        xaxis={"gridcolor": "#1A3527"},
        yaxis={"gridcolor": "#1A3527"},
        height=340,
        margin={"l": 20, "r": 20, "t": 45, "b": 30},
    )
    return fig


def build_em_log_likelihood_figure(log_likelihoods: Sequence[float]) -> go.Figure:
    """Plot EM log-likelihood progression across iterations."""
    fig = go.Figure(
        go.Scatter(
            x=list(range(len(log_likelihoods))),
            y=list(log_likelihoods),
            mode="lines+markers",
            line={"width": 2.8, "color": "#B6FF65"},
            marker={"size": 6, "color": "#65DDA0"},
            name="Log-Likelihood",
        )
    )
    fig.update_layout(
        title={"text": "EM Log-Likelihood Progression", "font": {"color": "#F2F7F0", "size": 15}},
        paper_bgcolor="#0C1E17",
        plot_bgcolor="#07130F",
        font={"color": "#9BAFA1"},
        xaxis_title="Iteration",
        yaxis_title="Log-Likelihood",
        xaxis={"gridcolor": "#1A3527"},
        yaxis={"gridcolor": "#1A3527"},
        height=300,
        margin={"l": 20, "r": 20, "t": 45, "b": 30},
    )
    return fig


def build_hmm_posteriors_figure(
    posteriors: Sequence[Mapping[str, float]],
    observations: Sequence[str],
) -> go.Figure:
    """Plot HMM Forward state filtering probabilities across time steps."""
    steps = [f"t={i + 1} ({obs})" for i, obs in enumerate(observations)]
    states = list(posteriors[0].keys()) if posteriors else []
    colors = ["#B6FF65", "#65DDA0", "#38BDF8"]

    fig = go.Figure()
    for idx, state in enumerate(states):
        fig.add_trace(
            go.Scatter(
                x=steps,
                y=[float(p[state]) for p in posteriors],
                mode="lines+markers",
                line={"width": 2.8, "color": colors[idx % len(colors)]},
                marker={"size": 8},
                name=f"P({state} | O_1:t)",
            )
        )
    fig.update_layout(
        title={"text": "HMM Forward Filtering Posteriors", "font": {"color": "#F2F7F0", "size": 15}},
        paper_bgcolor="#0C1E17",
        plot_bgcolor="#07130F",
        font={"color": "#9BAFA1"},
        legend={"bgcolor": "rgba(16, 39, 29, 0.75)", "bordercolor": "#244333", "borderwidth": 1},
        xaxis_title="Time Step (Observation)",
        yaxis_title="Probability",
        xaxis={"gridcolor": "#1A3527"},
        yaxis={"range": [0, 1.05], "gridcolor": "#1A3527"},
        height=320,
        margin={"l": 20, "r": 20, "t": 45, "b": 30},
    )
    return fig
