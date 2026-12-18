"""Plotly charts for Bayesian networks, Gaussian Mixture EM, and HMM inference."""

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
            marker_color=["#2563eb", "#64748b"][: len(labels)],
        )
    )
    fig.update_layout(
        title=f"Posterior Distribution P({query_var} | evidence)",
        xaxis_title=query_var,
        yaxis_title="Probability",
        yaxis={"range": [0, 1.08]},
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
            opacity=0.45,
            nbinsx=min(20, max(6, len(arr))),
        )
    )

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
                line={"dash": "dash"},
                name=f"Component {idx} (w={w:.2f}, μ={mu:.2f})",
            )
        )

    fig.add_trace(
        go.Scatter(
            x=grid,
            y=total_pdf,
            mode="lines",
            line={"width": 3, "color": "#0f172a"},
            name="Total Mixture PDF",
        )
    )
    fig.update_layout(
        title="1D Gaussian Mixture Fit",
        xaxis_title="Value",
        yaxis_title="Density",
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
            name="Log-Likelihood",
        )
    )
    fig.update_layout(
        title="EM Log-Likelihood Progression",
        xaxis_title="Iteration",
        yaxis_title="Log-Likelihood",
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

    fig = go.Figure()
    for state in states:
        fig.add_trace(
            go.Scatter(
                x=steps,
                y=[float(p[state]) for p in posteriors],
                mode="lines+markers",
                name=f"P({state} | O_1:t)",
            )
        )
    fig.update_layout(
        title="HMM Forward Filtering Posteriors",
        xaxis_title="Time Step (Observation)",
        yaxis_title="Probability",
        yaxis={"range": [0, 1.05]},
        height=320,
        margin={"l": 20, "r": 20, "t": 45, "b": 30},
    )
    return fig
