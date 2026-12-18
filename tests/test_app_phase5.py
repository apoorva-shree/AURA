"""Phase 5 UI smoke tests for puzzle modes in AI Playground."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

PLAYGROUND_PATH = (
    Path(__file__).resolve().parent.parent / "pages" / "2_AI_Playground.py"
)


def test_playground_puzzle_modes_render_and_validate() -> None:
    at = AppTest.from_file(PLAYGROUND_PATH, default_timeout=10).run()
    assert not at.exception

    for mode in ("8-Puzzle (A*)", "Towers of Hanoi", "Wumpus World"):
        at.sidebar.radio[0].set_value(mode).run()
        assert not at.exception
        assert at.metric[-1].value == "Passed"
