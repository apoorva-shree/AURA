"""Phase 6 UI smoke tests for the Probabilistic Reasoning page."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

PROB_PATH = (
    Path(__file__).resolve().parent.parent / "pages" / "3_Probabilistic.py"
)


def test_probabilistic_page_modes_render_and_validate() -> None:
    at = AppTest.from_file(PROB_PATH, default_timeout=10).run()
    assert not at.exception
    assert at.metric[-1].value == "Passed"

    for mode in ("Gaussian Mixture (EM)", "HMM (Forward & Viterbi)"):
        at.sidebar.radio[0].set_value(mode).run()
        assert not at.exception
        assert at.metric[-1].value == "Passed"
