"""Independent validators for Bayesian network, GMM EM, and HMM outputs."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from src.algorithms.probabilistic.hmm import HiddenMarkovModel


def _is_prob_dist(values: Sequence[float], tol: float = 1e-6) -> bool:
    if not values:
        return False
    for v in values:
        if not math.isfinite(v) or v < -tol or v > 1.0 + tol:
            return False
    return math.isclose(sum(values), 1.0, rel_tol=tol, abs_tol=tol)


def validate_bn_result(result: Mapping[str, Any]) -> tuple[bool, str]:
    """Verify Bayesian network posterior sums to 1 with valid probabilities."""
    dist = result.get("distribution")
    norm = result.get("normalization_constant")
    if not isinstance(dist, Mapping) or not dist:
        return False, "BN distribution must be a non-empty mapping"
    if not _is_prob_dist(list(dist.values())):
        return False, f"BN posterior probabilities do not sum to 1: {dict(dist)}"
    if norm is None or float(norm) <= 0.0:
        return False, f"Invalid normalization constant: {norm!r}"
    return True, "BN posterior sums to 1.0"


def validate_gmm_result(
    data: Sequence[float],
    result: Mapping[str, Any],
    tol: float = 1e-6,
) -> tuple[bool, str]:
    """Verify GMM weights/responsibilities sum to 1 and log-likelihood is non-decreasing."""
    weights = result.get("weights", [])
    variances = result.get("variances", [])
    resps = result.get("responsibilities", [])
    lls = result.get("log_likelihoods", [])

    if not _is_prob_dist(weights, tol=tol):
        return False, f"GMM mixing weights do not sum to 1: {weights}"
    if not variances or any(float(v) <= 0.0 or not math.isfinite(float(v)) for v in variances):
        return False, "GMM variances must all be finite and > 0"
    if len(resps) != len(data):
        return False, "Responsibility count does not match data length"
    for idx, row in enumerate(resps):
        if not _is_prob_dist(row, tol=tol):
            return False, f"Responsibilities for sample {idx} do not sum to 1"
    if not lls or any(not math.isfinite(float(v)) for v in lls):
        return False, "EM log-likelihood history must be finite and non-empty"
    for idx in range(1, len(lls)):
        if float(lls[idx]) < float(lls[idx - 1]) - tol:
            return (
                False,
                f"EM log-likelihood decreased at step {idx}: {lls[idx]} < {lls[idx - 1]}",
            )
    return True, f"Valid GMM EM ({len(weights)} components, monotonic log-likelihood)"


def validate_hmm_forward_result(result: Mapping[str, Any]) -> tuple[bool, str]:
    """Verify HMM Forward sequence likelihood and per-step posteriors sum to 1."""
    seq_prob = result.get("sequence_probability")
    posteriors = result.get("posteriors")
    if seq_prob is None or not math.isfinite(float(seq_prob)) or not (0.0 <= float(seq_prob) <= 1.0):
        return False, f"Invalid HMM sequence probability: {seq_prob!r}"
    if not isinstance(posteriors, list) or not posteriors:
        return False, "HMM posteriors must be a non-empty list"
    for t, step_dist in enumerate(posteriors):
        if not isinstance(step_dist, Mapping) or not _is_prob_dist(list(step_dist.values())):
            return False, f"HMM posterior at step {t} does not sum to 1"
    return True, f"Valid HMM Forward filtering across {len(posteriors)} step(s)"


def validate_hmm_viterbi_result(
    model: HiddenMarkovModel,
    obs_seq: Sequence[str],
    result: Mapping[str, Any],
) -> tuple[bool, str]:
    """Independently verify Viterbi state path length and exact joint probability."""
    path = result.get("best_path")
    reported_prob = result.get("best_probability")
    if not isinstance(path, list) or len(path) != len(obs_seq):
        return False, "Viterbi path length must match observation sequence length"
    if any(state not in model.states for state in path):
        return False, "Viterbi path contains unknown state"

    exact_prob = model.start_prob[path[0]] * model.emit_prob[path[0]][obs_seq[0]]
    for t in range(1, len(obs_seq)):
        exact_prob *= model.trans_prob[path[t - 1]][path[t]] * model.emit_prob[path[t]][obs_seq[t]]

    if reported_prob is None or not math.isclose(
        exact_prob, float(reported_prob), rel_tol=1e-6, abs_tol=1e-9
    ):
        return False, f"Viterbi probability mismatch: reported {reported_prob}, exact {exact_prob}"
    return True, f"Valid Viterbi path ({' -> '.join(path)})"
