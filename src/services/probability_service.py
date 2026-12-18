"""Service layer for Bayesian Network, Gaussian Mixture EM, and HMM inference."""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from typing import Any

from src.algorithms.probabilistic import (
    build_alarm_network,
    build_umbrella_hmm,
    fit_gmm_em,
    hmm_forward,
    hmm_viterbi,
    infer_posterior,
    validate_bn_result,
    validate_gmm_result,
    validate_hmm_forward_result,
    validate_hmm_viterbi_result,
)

GMM_PRESET_DATASETS: dict[str, list[float]] = {
    "Bimodal Study Hours (2 clusters)": [
        1.2, 1.5, 1.8, 2.0, 2.1, 2.3, 1.7, 1.9,
        6.8, 7.1, 7.4, 7.5, 7.8, 8.0, 7.2, 7.6,
    ],
    "Trimodal Scores (3 clusters)": [
        35.0, 38.0, 40.0, 37.0, 41.0,
        62.0, 65.0, 64.0, 67.0, 63.0,
        88.0, 91.0, 90.0, 93.0, 89.0,
    ],
}


def run_alarm_bn_inference(
    query_var: str = "Burglary",
    evidence: Mapping[str, bool] | None = None,
) -> dict[str, Any]:
    """Run exact enumeration on the Alarm Bayesian Network and validate output."""
    t0 = time.perf_counter()
    net = build_alarm_network()
    result = infer_posterior(net, query_var, evidence=evidence)
    timing_ms = round((time.perf_counter() - t0) * 1000, 3)
    validated, validation_message = validate_bn_result(result)
    return {
        "result": result,
        "variables": list(net.topo_order),
        "validated": validated,
        "validation_message": validation_message,
        "timing_ms": timing_ms,
    }


def run_gmm_em(
    data: Sequence[float],
    n_components: int = 2,
    seed: int = 42,
) -> dict[str, Any]:
    """Fit a 1D Gaussian Mixture Model via EM and validate output."""
    t0 = time.perf_counter()
    result = fit_gmm_em(data, n_components=n_components, seed=seed)
    timing_ms = round((time.perf_counter() - t0) * 1000, 3)
    validated, validation_message = validate_gmm_result(data, result)
    return {
        "result": result,
        "validated": validated,
        "validation_message": validation_message,
        "timing_ms": timing_ms,
    }


def run_umbrella_hmm(obs_seq: Sequence[str]) -> dict[str, Any]:
    """Run HMM Forward filtering and Viterbi decoding on the Umbrella HMM."""
    t0 = time.perf_counter()
    model = build_umbrella_hmm()
    forward_res = hmm_forward(model, obs_seq)
    viterbi_res = hmm_viterbi(model, obs_seq)
    timing_ms = round((time.perf_counter() - t0) * 1000, 3)

    fwd_ok, fwd_msg = validate_hmm_forward_result(forward_res)
    vit_ok, vit_msg = validate_hmm_viterbi_result(model, obs_seq, viterbi_res)
    return {
        "forward": forward_res,
        "viterbi": viterbi_res,
        "validated": fwd_ok and vit_ok,
        "validation_message": f"{fwd_msg}; {vit_msg}",
        "timing_ms": timing_ms,
    }
