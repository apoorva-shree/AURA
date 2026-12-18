"""Expectation-Maximization (EM) for a 1D Gaussian Mixture Model."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

import numpy as np


def _log_gaussian_pdf(x: np.ndarray, mean: float, variance: float) -> np.ndarray:
    """Compute log N(x | mean, variance) elementwise."""
    return -0.5 * (
        math.log(2.0 * math.pi * variance) + ((x - mean) ** 2) / variance
    )


def fit_gmm_em(
    data: Sequence[float],
    n_components: int = 2,
    max_iter: int = 100,
    tol: float = 1e-6,
    reg_covar: float = 1e-6,
    seed: int = 42,
) -> dict[str, Any]:
    """Fit a 1D Gaussian Mixture Model using Expectation-Maximization (EM).

    Inputs:
        data: Sequence of 1D finite observations (length >= n_components).
        n_components: Number of Gaussian mixture components (>= 1).
        max_iter: Maximum EM iterations.
        tol: Convergence threshold on log-likelihood improvement.
        reg_covar: Minimum variance floor to avoid singular component collapse.
        seed: Random seed controlling initial component means.

    Assumptions:
        Observations are i.i.d. draws from a mixture of univariate Gaussians.
        Uses log-sum-exp normalization in the E-step for numerical stability.

    Complexity:
        Time: O(iterations * N * K) for N points and K components.
        Space: O(N * K) for the responsibility matrix.

    Limitations:
        EM converges to a local optimum of the log-likelihood depending on
        initial means; 1D formulation only in this module.
    """
    arr = np.asarray(list(data), dtype=float)
    if arr.ndim != 1 or arr.size == 0:
        raise ValueError("data must be a non-empty 1D sequence of numbers.")
    if not np.all(np.isfinite(arr)):
        raise ValueError("data must contain only finite numbers.")
    if n_components < 1 or n_components > arr.size:
        raise ValueError(
            f"n_components must be in 1..{arr.size}, got {n_components}"
        )
    if reg_covar <= 0:
        raise ValueError("reg_covar must be > 0.")

    rng = np.random.default_rng(seed)
    unique_vals = np.unique(arr)
    if unique_vals.size >= n_components:
        means = rng.choice(unique_vals, size=n_components, replace=False).astype(float)
    else:
        means = np.linspace(float(arr.min()), float(arr.max()), num=n_components)

    weights = np.full(n_components, 1.0 / n_components, dtype=float)
    base_var = max(float(np.var(arr)), reg_covar)
    variances = np.full(n_components, base_var, dtype=float)

    log_likelihoods: list[float] = []
    responsibilities = np.zeros((arr.size, n_components), dtype=float)
    converged = False
    iterations = 0

    for step in range(max_iter):
        # E-step (computed in log-space for stability)
        log_weighted = np.column_stack(
            [
                math.log(max(float(weights[k]), 1e-15))
                + _log_gaussian_pdf(arr, float(means[k]), float(variances[k]))
                for k in range(n_components)
            ]
        )
        max_log = np.max(log_weighted, axis=1, keepdims=True)
        log_norm = max_log[:, 0] + np.log(
            np.sum(np.exp(log_weighted - max_log), axis=1)
        )
        ll = float(np.sum(log_norm))
        log_likelihoods.append(ll)
        responsibilities = np.exp(log_weighted - log_norm[:, None])

        if step > 0 and abs(ll - log_likelihoods[-2]) <= tol:
            converged = True
            iterations = step
            break

        # M-step
        nk = np.sum(responsibilities, axis=0)
        weights = np.maximum(nk / arr.size, 1e-12)
        weights /= np.sum(weights)

        for k in range(n_components):
            if nk[k] <= 1e-12:
                continue
            means[k] = float(np.sum(responsibilities[:, k] * arr) / nk[k])
            diff = arr - means[k]
            variances[k] = max(
                float(np.sum(responsibilities[:, k] * (diff ** 2)) / nk[k]),
                reg_covar,
            )
        iterations = step + 1

    if not converged:
        # Record final log-likelihood after the last M-step
        log_weighted = np.column_stack(
            [
                math.log(max(float(weights[k]), 1e-15))
                + _log_gaussian_pdf(arr, float(means[k]), float(variances[k]))
                for k in range(n_components)
            ]
        )
        max_log = np.max(log_weighted, axis=1, keepdims=True)
        log_norm = max_log[:, 0] + np.log(
            np.sum(np.exp(log_weighted - max_log), axis=1)
        )
        log_likelihoods.append(float(np.sum(log_norm)))
        responsibilities = np.exp(log_weighted - log_norm[:, None])

    # Sort components by ascending mean for deterministic, readable output
    order = np.argsort(means)
    weights = weights[order]
    means = means[order]
    variances = variances[order]
    responsibilities = responsibilities[:, order]

    return {
        "n_components": n_components,
        "weights": [float(w) for w in weights],
        "means": [float(m) for m in means],
        "variances": [float(v) for v in variances],
        "responsibilities": [[float(p) for p in row] for row in responsibilities],
        "log_likelihoods": log_likelihoods,
        "final_log_likelihood": log_likelihoods[-1],
        "iterations": iterations,
        "converged": converged,
        "seed": seed,
    }
