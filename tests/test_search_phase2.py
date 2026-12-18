"""Phase 2 tests for DFS, IDS, D* Lite, cycles, unreachable goals, and chat routing."""

from __future__ import annotations

import math

import pytest

from src.agent.assistant import respond
from src.algorithms.search import (
    DStarLite,
    astar_search,
    bfs_search,
    dfs_search,
    dstar_lite_search,
    ids_search,
    validate_search_result,
)

ALL_SEARCH_FNS = (
    bfs_search,
    astar_search,
    dfs_search,
    ids_search,
    dstar_lite_search,
)


def test_all_algorithms_handle_cycles_and_self_loops() -> None:
    cyclic_graph = {
        "S": {"S": 1.0, "A": 2.0, "B": 10.0},
        "A": {"S": 2.0, "A": 1.0, "C": 2.0, "B": 1.0},
        "B": {"A": 1.0, "G": 5.0},
        "C": {"A": 2.0, "G": 1.0},
        "G": {"C": 1.0, "B": 5.0},
    }
    for fn in ALL_SEARCH_FNS:
        res = fn(cyclic_graph, "S", "G")
        assert res["path"] is not None
        ok, msg = validate_search_result(cyclic_graph, "S", "G", res)
        assert ok is True, msg

    # Weighted-optimal algorithms must find S -> A -> C -> G (cost 5).
    for opt_fn in (astar_search, dstar_lite_search):
        res = opt_fn(cyclic_graph, "S", "G")
        assert res["cost"] == 5.0
        assert res["path"] == ["S", "A", "C", "G"]


def test_all_algorithms_handle_unreachable_goals_with_cycles() -> None:
    graph = {
        "A": {"B": 1.0},
        "B": {"A": 1.0, "C": 2.0},
        "C": {"A": 3.0},
        "X": {"Y": 1.0},
        "Y": {"X": 1.0},
    }
    for fn in ALL_SEARCH_FNS:
        res = fn(graph, "A", "Y")
        assert res["path"] is None
        assert res["cost"] is None
        ok, msg = validate_search_result(graph, "A", "Y", res)
        assert ok is True, msg


def test_ids_finds_fewest_hops_on_weighted_graph() -> None:
    graph = {
        "S": {"A": 1.0, "Shortcut": 50.0},
        "A": {"B": 1.0},
        "B": {"G": 1.0},
        "Shortcut": {"G": 50.0},
        "G": {},
    }
    res = ids_search(graph, "S", "G")
    assert res["path"] == ["S", "Shortcut", "G"]
    assert res["cost"] == 100.0
    ok, _ = validate_search_result(graph, "S", "G", res)
    assert ok is True


def test_dstar_lite_matches_fresh_astar_after_cost_changes() -> None:
    graph = {
        "S": {"A": 1.0, "B": 4.0},
        "A": {"B": 2.0, "C": 2.0},
        "B": {"C": 1.0, "G": 5.0},
        "C": {"G": 3.0},
        "G": {},
    }
    planner = DStarLite(graph, "S", "G")

    # Initial plan: S -> A -> C -> G (cost 6)
    init_res = planner.compute_shortest_path()
    fresh_init = astar_search(planner.current_graph(), "S", "G")
    assert init_res["cost"] == fresh_init["cost"] == 6.0
    assert validate_search_result(planner.current_graph(), "S", "G", init_res)[0]

    # 1) Edge cost increase on (C, G): 3 -> 20; optimal route becomes S -> A -> B -> G (cost 8)
    planner.update_edge_cost("C", "G", 20.0)
    res_inc = planner.replan()
    fresh_inc = astar_search(planner.current_graph(), "S", "G")
    assert res_inc["cost"] == fresh_inc["cost"] == 8.0
    assert validate_search_result(planner.current_graph(), "S", "G", res_inc)[0]

    # 2) Edge cost decrease creating a cheaper path: (S, B): 4 -> 1; S -> B -> G (cost 6)
    planner.update_edge_cost("S", "B", 1.0)
    res_dec = planner.replan()
    fresh_dec = astar_search(planner.current_graph(), "S", "G")
    assert res_dec["cost"] == fresh_dec["cost"] == 6.0
    assert validate_search_result(planner.current_graph(), "S", "G", res_dec)[0]

    # 3) Block remaining routes to G -> must report unreachable matching fresh A*
    planner.update_edge_cost("C", "G", None)
    planner.update_edge_cost("B", "G", math.inf)
    res_blocked = planner.replan()
    fresh_blocked = astar_search(planner.current_graph(), "S", "G")
    assert res_blocked["path"] is None
    assert fresh_blocked["path"] is None
    assert validate_search_result(planner.current_graph(), "S", "G", res_blocked)[0]


def test_dstar_lite_move_start_and_zero_cost_cycle_safety() -> None:
    graph = {
        "S": {"A": 0.0, "B": 5.0},
        "A": {"S": 0.0, "B": 1.0},
        "B": {"G": 2.0},
        "G": {},
    }
    planner = DStarLite(graph, "S", "G")
    res = planner.compute_shortest_path()
    fresh = astar_search(planner.current_graph(), "S", "G")
    assert res["cost"] == fresh["cost"] == 3.0
    assert res["path"] == ["S", "A", "B", "G"]

    planner.move_start("A")
    planner.update_edge_cost("B", "G", 10.0)
    moved_res = planner.replan()
    moved_fresh = astar_search(planner.current_graph(), "A", "G")
    assert moved_res["cost"] == moved_fresh["cost"] == 11.0
    assert validate_search_result(planner.current_graph(), "A", "G", moved_res)[0]


def test_dstar_lite_rejects_negative_weights() -> None:
    with pytest.raises(ValueError):
        DStarLite({"A": {"B": -1.0}, "B": {}}, "A", "B")

    planner = DStarLite({"A": {"B": 2.0}, "B": {}}, "A", "B")
    with pytest.raises(ValueError):
        planner.update_edge_cost("A", "B", -5.0)


def test_agent_routes_dfs_ids_and_dstar_lite() -> None:
    for prompt, expected_tool in (
        ("Use DFS from Library to Cafeteria", "search.dfs"),
        ("Use IDS to find path from Library to Cafeteria", "search.ids"),
        ("Run D* Lite from Library to Cafeteria", "search.dstar_lite"),
    ):
        out = respond(prompt)
        assert out["trace"]["tool"] == expected_tool
        assert out["trace"]["validated"] is True
        assert "Path found" in out["reply"]
