"""UI redesign tests: algorithm explanation panel coverage & dynamic updates."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.services.search_playground_service import SEARCH_ALGORITHMS
from src.ui.explanations import ALGORITHM_EXPLANATIONS, get_algorithm_explanation

PLAYGROUND_PATH = Path(__file__).resolve().parent.parent / "pages" / "2_AI_Playground.py"
PROB_PATH = Path(__file__).resolve().parent.parent / "pages" / "3_Probabilistic.py"


def test_every_playground_and_probabilistic_model_has_explanation() -> None:
    expected_keys = set(SEARCH_ALGORITHMS.keys()) | {
        "8-Puzzle (A*)",
        "Towers of Hanoi",
        "Wumpus World",
        "Bayesian Network",
        "Gaussian Mixture (EM)",
        "HMM (Forward & Viterbi)",
    }
    assert expected_keys.issubset(set(ALGORITHM_EXPLANATIONS.keys()))
    for key in expected_keys:
        info = get_algorithm_explanation(key)
        assert info is not None
        assert len(info["steps"]) >= 3
        assert info["summary"]
        assert info["best_for"]
        assert info["key_idea"]
        assert info["output"]


def test_playground_explanation_updates_dynamically_on_selection() -> None:
    at = AppTest.from_file(PLAYGROUND_PATH, default_timeout=10).run()
    assert not at.exception
    html_blocks = "\n".join(m.value for m in at.markdown)
    assert "A* Search — How it works" in html_blocks

    # Switch algorithm selector to BFS and verify explanation switches immediately
    at.selectbox[0].set_value("BFS (Fewest Hops)").run()
    assert not at.exception
    html_blocks_bfs = "\n".join(m.value for m in at.markdown)
    assert "Breadth-First Search (BFS) — How it works" in html_blocks_bfs

    # Switch mode to 8-Puzzle and verify explanation updates
    at.sidebar.radio[0].set_value("8-Puzzle (A*)").run()
    assert not at.exception
    html_blocks_8p = "\n".join(m.value for m in at.markdown)
    assert "8-Puzzle with A* &amp; Manhattan Distance — How it works" in html_blocks_8p


def test_probabilistic_explanation_updates_dynamically_on_selection() -> None:
    at = AppTest.from_file(PROB_PATH, default_timeout=10).run()
    assert not at.exception
    assert "Bayesian Network (Exact Enumeration) — How it works" in "\n".join(
        m.value for m in at.markdown
    )

    at.sidebar.radio[0].set_value("Gaussian Mixture (EM)").run()
    assert not at.exception
    assert "Gaussian Mixture Model (EM) — How it works" in "\n".join(
        m.value for m in at.markdown
    )

    at.sidebar.radio[0].set_value("HMM (Forward & Viterbi)").run()
    assert not at.exception
    assert "Hidden Markov Model (Forward &amp; Viterbi) — How it works" in "\n".join(
        m.value for m in at.markdown
    )
