"""Probabilistic Reasoning page — Dark Purple Theme, top nav, Controls expander, and footer."""

from __future__ import annotations

import streamlit as st

from src.llm.gemini_client import GeminiClient
from src.services.probability_service import (
    GMM_PRESET_DATASETS,
    run_alarm_bn_inference,
    run_gmm_em,
    run_umbrella_hmm,
)
from src.ui import (
    inject_luminous_theme,
    render_algorithm_explanation,
    render_footer,
    render_nav,
    render_page_header,
)
from src.visualization.probability_view import (
    build_bn_posterior_figure,
    build_em_log_likelihood_figure,
    build_gmm_density_figure,
    build_hmm_posteriors_figure,
)


def _render_bn_mode() -> None:
    render_algorithm_explanation("Bayesian Network", badge_text="Exact Inference")

    st.subheader("Alarm Network Controls")
    all_vars = ["Burglary", "Earthquake", "Alarm", "JohnCalls", "MaryCalls"]
    query_var = st.selectbox("Query Variable", all_vars, index=0)

    evidence: dict[str, bool] = {}
    st.markdown("**Observed Evidence (optional):**")
    cols = st.columns(4)
    ev_vars = [v for v in all_vars if v != query_var]
    for col, var in zip(cols, ev_vars):
        default_idx = 1 if var in ("JohnCalls", "MaryCalls") and query_var == "Burglary" else 0
        choice = col.selectbox(var, ["Unobserved", "True", "False"], index=default_idx)
        if choice != "Unobserved":
            evidence[var] = choice == "True"

    outcome = run_alarm_bn_inference(query_var=query_var, evidence=evidence)
    res = outcome["result"]
    dist = res["distribution"]

    c1, c2, c3 = st.columns(3)
    c1.metric(f"P({query_var}=True | E)", f"{dist[True]:.4f}")
    c2.metric(f"P({query_var}=False | E)", f"{dist[False]:.4f}")
    c3.metric("Validation", "Passed" if outcome["validated"] else "Failed")

    st.plotly_chart(build_bn_posterior_figure(dist, query_var), width="stretch")


def _render_gmm_mode() -> None:
    render_algorithm_explanation("Gaussian Mixture (EM)", badge_text="Unsupervised EM")

    st.subheader("Mixture Model Controls")
    preset_name = st.selectbox("Dataset", list(GMM_PRESET_DATASETS.keys()) + ["Custom"])
    if preset_name == "Custom":
        raw = st.text_input(
            "Comma-separated numbers",
            value="1.0, 1.4, 1.8, 2.0, 6.5, 7.0, 7.4, 7.8",
        )
        try:
            data = [float(x.strip()) for x in raw.split(",") if x.strip()]
        except ValueError:
            st.error("Please enter valid comma-separated numbers.")
            return
    else:
        data = GMM_PRESET_DATASETS[preset_name]

    col1, col2 = st.columns(2)
    n_components = col1.slider("Components (K)", min_value=1, max_value=4, value=2)
    seed = col2.number_input("Seed", min_value=0, max_value=10000, value=42, step=1)

    try:
        outcome = run_gmm_em(data, n_components=int(n_components), seed=int(seed))
    except ValueError as exc:
        st.error(f"Invalid GMM parameters: {exc}")
        return

    res = outcome["result"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Iterations", str(res["iterations"]))
    c2.metric("Converged", "Yes" if res["converged"] else "No")
    c3.metric("Final Log-Likelihood", f"{res['final_log_likelihood']:.3f}")
    c4.metric("Validation", "Passed" if outcome["validated"] else "Failed")

    st.plotly_chart(build_gmm_density_figure(data, res), width="stretch")
    st.plotly_chart(
        build_em_log_likelihood_figure(res["log_likelihoods"]),
        width="stretch",
    )


def _render_hmm_mode() -> None:
    render_algorithm_explanation("HMM (Forward & Viterbi)", badge_text="Sequential Model")

    st.subheader("Umbrella World Controls")
    raw_obs = st.text_input(
        "Observation Sequence (Umbrella / NoUmbrella)",
        value="Umbrella, Umbrella, NoUmbrella, Umbrella",
    )
    obs_seq = [token.strip() for token in raw_obs.split(",") if token.strip()]
    try:
        outcome = run_umbrella_hmm(obs_seq)
    except ValueError as exc:
        st.error(f"Invalid observation sequence: {exc}")
        return

    fwd = outcome["forward"]
    vit = outcome["viterbi"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("P(Observations)", f"{fwd['sequence_probability']:.5f}")
    c2.metric("Final P(Rain | O)", f"{fwd['final_posterior']['Rain']:.4f}")
    c3.metric("Viterbi Path Prob", f"{vit['best_probability']:.5f}")
    c4.metric("Validation", "Passed" if outcome["validated"] else "Failed")

    st.info(f"**Most likely hidden state sequence (Viterbi):** `{' -> '.join(vit['best_path'])}`")
    st.plotly_chart(
        build_hmm_posteriors_figure(fwd["posteriors"], obs_seq),
        width="stretch",
    )


def main() -> None:
    """Render the AURA Probabilistic Reasoning page."""
    st.set_page_config(
        page_title="AURA — Probabilistic AI",
        page_icon="🎲",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_luminous_theme()
    llm_status = GeminiClient().status()

    render_nav(active="pages/3_Probabilistic.py", llm_status=llm_status)

    render_page_header(
        kicker="Uncertainty & Inference",
        title="Probabilistic Reasoning",
        subtitle=(
            "Exact Bayesian network enumeration, 1D Gaussian Mixture EM, and HMM Forward/Viterbi "
            "with live model explanations and sum-to-1 validation."
        ),
    )

    with st.expander("Controls", expanded=True):
        mode = st.radio(
            "Probabilistic Model",
            ["Bayesian Network", "Gaussian Mixture (EM)", "HMM (Forward & Viterbi)"],
            horizontal=True,
        )

    if mode == "Bayesian Network":
        _render_bn_mode()
    elif mode == "Gaussian Mixture (EM)":
        _render_gmm_mode()
    else:
        _render_hmm_mode()

    render_footer()


if __name__ == "__main__":
    main()
