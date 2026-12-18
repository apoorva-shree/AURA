"""Discrete Hidden Markov Model: Forward filtering and Viterbi decoding."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any


def _validate_dist(name: str, keys: Sequence[str], dist: Mapping[str, float]) -> dict[str, float]:
    if set(dist.keys()) != set(keys):
        raise ValueError(f"{name} must cover exact keys {list(keys)}, got {list(dist.keys())}")
    cleaned: dict[str, float] = {}
    total = 0.0
    for k in keys:
        p = float(dist[k])
        if not math.isfinite(p) or p < 0.0 or p > 1.0:
            raise ValueError(f"Invalid probability {p} in {name}[{k!r}]")
        cleaned[k] = p
        total += p
    if not math.isclose(total, 1.0, rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError(f"{name} sums to {total}, expected 1.0")
    return cleaned


class HiddenMarkovModel:
    """Discrete-time, discrete-state Hidden Markov Model (HMM)."""

    def __init__(
        self,
        states: Sequence[str],
        observations: Sequence[str],
        start_prob: Mapping[str, float],
        trans_prob: Mapping[str, Mapping[str, float]],
        emit_prob: Mapping[str, Mapping[str, float]],
    ) -> None:
        self.states = list(states)
        self.observations = list(observations)
        if not self.states or not self.observations:
            raise ValueError("HMM states and observations must be non-empty.")

        self.start_prob = _validate_dist("start_prob", self.states, start_prob)
        if set(trans_prob.keys()) != set(self.states):
            raise ValueError("trans_prob must have one row per state")
        self.trans_prob = {
            s: _validate_dist(f"trans_prob[{s!r}]", self.states, trans_prob[s])
            for s in self.states
        }
        if set(emit_prob.keys()) != set(self.states):
            raise ValueError("emit_prob must have one row per state")
        self.emit_prob = {
            s: _validate_dist(f"emit_prob[{s!r}]", self.observations, emit_prob[s])
            for s in self.states
        }


def _safe_log(p: float) -> float:
    return math.log(p) if p > 0.0 else -math.inf


def hmm_forward(model: HiddenMarkovModel, obs_seq: Sequence[str]) -> dict[str, Any]:
    """Compute exact observation likelihood and filtering state posteriors via Forward.

    Inputs:
        model: Validated ``HiddenMarkovModel``.
        obs_seq: Non-empty sequence of valid observation symbols.

    Assumptions:
        First-order Markov transitions and conditionally independent emissions.

    Complexity:
        Time: O(T * S^2) for sequence length T and S hidden states.
        Space: O(T * S) for storing normalized per-step state posteriors.

    Limitations:
        Direct unscaled alpha probabilities can underflow on very long sequences;
        here we compute exact unscaled likelihood for short-to-medium sequences
        alongside normalized filtering posteriors.
    """
    if not obs_seq:
        raise ValueError("obs_seq must be non-empty.")
    for obs in obs_seq:
        if obs not in model.observations:
            raise ValueError(f"Unknown observation symbol: {obs!r}")

    alphas: list[dict[str, float]] = []
    posteriors: list[dict[str, float]] = []

    alpha_0 = {
        s: model.start_prob[s] * model.emit_prob[s][obs_seq[0]]
        for s in model.states
    }
    norm_0 = sum(alpha_0.values())
    if norm_0 <= 0.0:
        raise ValueError("Observation sequence has zero probability under this HMM.")
    alphas.append(alpha_0)
    posteriors.append({s: alpha_0[s] / norm_0 for s in model.states})

    for obs in obs_seq[1:]:
        prev = alphas[-1]
        curr: dict[str, float] = {}
        for s_next in model.states:
            trans_sum = sum(
                prev[s_prev] * model.trans_prob[s_prev][s_next]
                for s_prev in model.states
            )
            curr[s_next] = trans_sum * model.emit_prob[s_next][obs]
        norm = sum(curr.values())
        if norm <= 0.0:
            raise ValueError("Observation sequence has zero probability under this HMM.")
        alphas.append(curr)
        posteriors.append({s: curr[s] / norm for s in model.states})

    seq_prob = sum(alphas[-1].values())
    return {
        "observations": list(obs_seq),
        "sequence_probability": float(seq_prob),
        "posteriors": posteriors,
        "final_posterior": posteriors[-1],
    }


def hmm_viterbi(model: HiddenMarkovModel, obs_seq: Sequence[str]) -> dict[str, Any]:
    """Find the most likely hidden state sequence using log-space Viterbi decoding.

    Inputs:
        model: Validated ``HiddenMarkovModel``.
        obs_seq: Non-empty sequence of valid observation symbols.

    Assumptions:
        Uses log-probabilities to prevent floating-point underflow on long chains.

    Complexity:
        Time: O(T * S^2) for sequence length T and S states.
        Space: O(T * S) for dynamic programming table and backpointers.

    Limitations:
        Finds the single best joint path, which may differ from the sequence of
        per-step most likely marginal states from Forward/Backward.
    """
    if not obs_seq:
        raise ValueError("obs_seq must be non-empty.")
    for obs in obs_seq:
        if obs not in model.observations:
            raise ValueError(f"Unknown observation symbol: {obs!r}")

    dp: list[dict[str, float]] = []
    backpointer: list[dict[str, str | None]] = []

    first_dp = {
        s: _safe_log(model.start_prob[s]) + _safe_log(model.emit_prob[s][obs_seq[0]])
        for s in model.states
    }
    dp.append(first_dp)
    backpointer.append({s: None for s in model.states})

    for obs in obs_seq[1:]:
        prev_dp = dp[-1]
        curr_dp: dict[str, float] = {}
        curr_bp: dict[str, str | None] = {}
        for s_next in model.states:
            best_score = -math.inf
            best_prev: str | None = None
            emit_log = _safe_log(model.emit_prob[s_next][obs])
            for s_prev in model.states:
                cand = prev_dp[s_prev] + _safe_log(model.trans_prob[s_prev][s_next]) + emit_log
                if cand > best_score:
                    best_score = cand
                    best_prev = s_prev
            curr_dp[s_next] = best_score
            curr_bp[s_next] = best_prev
        dp.append(curr_dp)
        backpointer.append(curr_bp)

    best_last_state = max(model.states, key=lambda s: dp[-1][s])
    best_log_prob = dp[-1][best_last_state]
    if math.isinf(best_log_prob) and best_log_prob < 0:
        raise ValueError("Observation sequence has zero probability under this HMM.")

    path: list[str] = [best_last_state]
    for t in range(len(obs_seq) - 1, 0, -1):
        prev_state = backpointer[t][path[-1]]
        if prev_state is None:
            raise ValueError("Viterbi backpointer broken.")
        path.append(prev_state)
    path.reverse()

    return {
        "observations": list(obs_seq),
        "best_path": path,
        "best_log_probability": float(best_log_prob),
        "best_probability": float(math.exp(best_log_prob)),
    }


def build_umbrella_hmm() -> HiddenMarkovModel:
    """Construct the classic Russell & Norvig Umbrella HMM."""
    return HiddenMarkovModel(
        states=["Rain", "NoRain"],
        observations=["Umbrella", "NoUmbrella"],
        start_prob={"Rain": 0.5, "NoRain": 0.5},
        trans_prob={
            "Rain": {"Rain": 0.7, "NoRain": 0.3},
            "NoRain": {"Rain": 0.3, "NoRain": 0.7},
        },
        emit_prob={
            "Rain": {"Umbrella": 0.9, "NoUmbrella": 0.1},
            "NoRain": {"Umbrella": 0.2, "NoUmbrella": 0.8},
        },
    )
