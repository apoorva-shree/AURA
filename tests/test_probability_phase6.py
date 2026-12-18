"""Phase 6 tests for Bayesian network, Gaussian Mixture EM, HMM Forward/Viterbi, and chat routing."""

from __future__ import annotations

import math

import pytest

from src.agent.assistant import respond
from src.algorithms.probabilistic import (
    BayesianNetwork,
    HiddenMarkovModel,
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


def test_alarm_bayesian_network_matches_known_toy_answers() -> None:
    net = build_alarm_network()

    # Exact prior check
    prior = infer_posterior(net, "Burglary")
    assert math.isclose(prior["distribution"][True], 0.001, rel_tol=1e-9)
    assert math.isclose(sum(prior["distribution"].values()), 1.0, abs_tol=1e-9)
    assert validate_bn_result(prior)[0] is True

    # Classic textbook query: P(Burglary | JohnCalls=True, MaryCalls=True) ~= 0.2841718
    post = infer_posterior(net, "Burglary", evidence={"JohnCalls": True, "MaryCalls": True})
    assert math.isclose(post["distribution"][True], 0.284171835, abs_tol=1e-6)
    assert math.isclose(sum(post["distribution"].values()), 1.0, abs_tol=1e-9)
    assert validate_bn_result(post)[0] is True


def test_bayesian_network_rejects_bad_cpts_and_cycles() -> None:
    with pytest.raises(ValueError):
        BayesianNetwork(
            {
                "A": {"domain": [True, False], "parents": [], "cpt": {True: 0.7, False: 0.7}},
            }
        )
    with pytest.raises(ValueError):
        BayesianNetwork(
            {
                "A": {
                    "domain": [True, False],
                    "parents": ["B"],
                    "cpt": {(True,): {True: 0.5, False: 0.5}, (False,): {True: 0.5, False: 0.5}},
                },
                "B": {
                    "domain": [True, False],
                    "parents": ["A"],
                    "cpt": {(True,): {True: 0.5, False: 0.5}, (False,): {True: 0.5, False: 0.5}},
                },
            }
        )


def test_gmm_em_weights_sum_to_one_and_log_likelihood_is_monotonic() -> None:
    data = [1.1, 1.4, 1.7, 1.9, 2.0, 2.2, 6.9, 7.2, 7.5, 7.8, 8.0, 8.3]
    for seed in (1, 7, 42):
        res = fit_gmm_em(data, n_components=2, seed=seed)
        assert math.isclose(sum(res["weights"]), 1.0, abs_tol=1e-7)
        for row in res["responsibilities"]:
            assert math.isclose(sum(row), 1.0, abs_tol=1e-7)

        lls = res["log_likelihoods"]
        for i in range(1, len(lls)):
            assert lls[i] >= lls[i - 1] - 1e-7

        # Component means should separate around ~1.7 and ~7.6
        assert res["means"][0] < 3.0 and res["means"][1] > 6.0
        ok, msg = validate_gmm_result(data, res)
        assert ok is True, msg


def test_gmm_validator_rejects_decreasing_log_likelihood() -> None:
    data = [1.0, 2.0, 7.0, 8.0]
    res = fit_gmm_em(data, n_components=2, seed=42)
    tampered = dict(res)
    tampered["log_likelihoods"] = [-5.0, -9.0]
    ok, _ = validate_gmm_result(data, tampered)
    assert ok is False


def test_umbrella_hmm_forward_and_viterbi_match_known_answers() -> None:
    hmm = build_umbrella_hmm()
    obs = ["Umbrella", "Umbrella"]

    fwd = hmm_forward(hmm, obs)
    assert math.isclose(fwd["posteriors"][0]["Rain"], 9.0 / 11.0, abs_tol=1e-9)
    assert math.isclose(fwd["posteriors"][1]["Rain"], 621.0 / 703.0, abs_tol=1e-9)
    assert math.isclose(fwd["sequence_probability"], 0.3515, abs_tol=1e-9)
    for step in fwd["posteriors"]:
        assert math.isclose(sum(step.values()), 1.0, abs_tol=1e-9)
    assert validate_hmm_forward_result(fwd)[0] is True

    vit = hmm_viterbi(hmm, obs)
    assert vit["best_path"] == ["Rain", "Rain"]
    assert math.isclose(vit["best_probability"], 0.5 * 0.9 * 0.7 * 0.9, abs_tol=1e-9)
    assert validate_hmm_viterbi_result(hmm, obs, vit)[0] is True


def test_hmm_rejects_unnormalized_distributions() -> None:
    with pytest.raises(ValueError):
        HiddenMarkovModel(
            states=["S0", "S1"],
            observations=["O0"],
            start_prob={"S0": 0.4, "S1": 0.4},
            trans_prob={"S0": {"S0": 0.5, "S1": 0.5}, "S1": {"S0": 0.5, "S1": 0.5}},
            emit_prob={"S0": {"O0": 1.0}, "S1": {"O0": 1.0}},
        )


def test_agent_routes_probability_queries() -> None:
    out_bn = respond("Run Bayesian network Alarm inference")
    assert out_bn["trace"]["tool"] == "prob.bayesian_network"
    assert out_bn["trace"]["validated"] is True
    assert "0.2842" in out_bn["reply"]

    out_gmm = respond("Fit a Gaussian mixture with EM")
    assert out_gmm["trace"]["tool"] == "prob.gmm_em"
    assert out_gmm["trace"]["validated"] is True

    out_hmm = respond("Run HMM Viterbi and forward filtering")
    assert out_hmm["trace"]["tool"] == "prob.hmm"
    assert out_hmm["trace"]["validated"] is True
