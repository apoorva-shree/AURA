"""Phase 2 smoke tests for AI Playground UI and service layer."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.services.search_playground_service import (
    PLAYGROUND_PRESETS,
    run_dstar_replan_comparison,
    run_playground_search,
)

PLAYGROUND_PATH = (
    Path(__file__).resolve().parent.parent / "pages" / "2_AI_Playground.py"
)


def test_playground_page_renders_and_updates_algorithm() -> None:
    at = AppTest.from_file(PLAYGROUND_PATH).run()
    assert not at.exception
    assert len(at.metric) == 4
    assert at.metric[3].value == "Passed"

    # Switch algorithm selector to IDS and re-run.
    at.selectbox[0].set_value("IDS (Iterative Deepening)").run()
    assert not at.exception
    assert at.metric[3].value == "Passed"


def test_playground_service_dstar_comparison_matches_astar() -> None:
    graph = PLAYGROUND_PRESETS["Cyclic Weighted Graph"]
    single = run_playground_search(graph, "D* Lite (Incremental Shortest Path)", "S", "G")
    assert single["validated"] is True
    assert single["result"]["cost"] == 11.0

    cmp = run_dstar_replan_comparison(graph, "S", "G", "C", "G", 50.0)
    assert cmp["dstar_validated"] is True
    assert cmp["astar_validated"] is True
    assert cmp["costs_match"] is True
