"""Phase 1 tests for BFS, A*, independent search validation, and module isolation."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from src.algorithms.search import astar_search, bfs_search, validate_search_result


def test_bfs_finds_fewest_hops_path() -> None:
    graph = {
        "A": {"B": 1.0, "C": 10.0},
        "B": {"D": 1.0},
        "D": {"E": 1.0},
        "C": {"E": 10.0},
        "E": {},
    }
    res = bfs_search(graph, "A", "E")
    assert res["path"] == ["A", "C", "E"]
    assert res["cost"] == 20.0
    assert res["expanded"] >= 1

    ok, _msg = validate_search_result(graph, "A", "E", res)
    assert ok is True


def test_astar_finds_lowest_weighted_cost_path() -> None:
    graph = {
        "A": {"B": 1.0, "C": 10.0},
        "B": {"D": 1.0},
        "D": {"E": 1.0},
        "C": {"E": 10.0},
        "E": {},
    }
    res = astar_search(graph, "A", "E")
    assert res["path"] == ["A", "B", "D", "E"]
    assert res["cost"] == 3.0
    assert res["expanded"] >= 1

    ok, _msg = validate_search_result(graph, "A", "E", res)
    assert ok is True


def test_astar_uses_admissible_heuristic() -> None:
    graph = {
        "S": {"A": 1.0, "B": 1.0},
        "A": {"G": 5.0},
        "B": {"G": 1.0},
        "G": {},
    }
    heuristic = {"S": 2.0, "A": 5.0, "B": 1.0, "G": 0.0}
    res = astar_search(graph, "S", "G", heuristic=lambda u, _g: heuristic[u])
    assert res["path"] == ["S", "B", "G"]
    assert res["cost"] == 2.0
    ok, _ = validate_search_result(graph, "S", "G", res)
    assert ok is True


def test_start_equals_goal() -> None:
    graph = {"A": {"B": 2.0}, "B": {}}
    for fn in (bfs_search, astar_search):
        res = fn(graph, "A", "A")
        assert res == {"path": ["A"], "cost": 0.0, "expanded": 0}
        ok, _ = validate_search_result(graph, "A", "A", res)
        assert ok is True


def test_unreachable_goal_is_validated() -> None:
    graph = {"A": {"B": 1.0}, "B": {}, "Z": {}}
    for fn in (bfs_search, astar_search):
        res = fn(graph, "A", "Z")
        assert res["path"] is None
        assert res["cost"] is None
        ok, msg = validate_search_result(graph, "A", "Z", res)
        assert ok is True
        assert "unreachable" in msg.lower()


def test_astar_rejects_negative_edge_weight() -> None:
    graph = {"A": {"B": -2.0}, "B": {}}
    with pytest.raises(ValueError):
        astar_search(graph, "A", "B")


def test_validator_rejects_tampered_results() -> None:
    graph = {"A": {"B": 2.0}, "B": {"C": 3.0}, "C": {}}

    bad_cost = {"path": ["A", "B", "C"], "cost": 99.0, "expanded": 2}
    ok, _ = validate_search_result(graph, "A", "C", bad_cost)
    assert ok is False

    bad_edge = {"path": ["A", "C"], "cost": 5.0, "expanded": 1}
    ok, _ = validate_search_result(graph, "A", "C", bad_edge)
    assert ok is False

    false_unreachable = {"path": None, "cost": None, "expanded": 1}
    ok, _ = validate_search_result(graph, "A", "C", false_unreachable)
    assert ok is False


def test_algorithms_have_no_streamlit_or_gemini_imports() -> None:
    algo_root = Path("src/algorithms")
    forbidden = {"streamlit", "google", "google.genai"}
    for py_file in algo_root.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in forbidden, (
                        f"Forbidden import {alias.name} in {py_file}"
                    )
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] not in forbidden, (
                    f"Forbidden import {node.module} in {py_file}"
                )
