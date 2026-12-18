"""Phase 5 tests for 8-puzzle, Towers of Hanoi, Wumpus World, and chat routing."""

from __future__ import annotations

import pytest

from src.agent.assistant import respond
from src.algorithms.problem_solving import (
    WumpusAgent,
    WumpusEnvironment,
    is_solvable,
    manhattan_distance,
    run_wumpus_simulation,
    solve_eight_puzzle,
    solve_hanoi,
    validate_eight_puzzle_result,
    validate_hanoi_result,
    validate_wumpus_result,
)


def test_eight_puzzle_solvable_and_admissible_heuristic() -> None:
    initial = [4, 1, 3, 7, 2, 5, 0, 8, 6]
    assert is_solvable(initial) is True
    res = solve_eight_puzzle(initial)
    assert res["solvable"] is True
    assert res["steps"] is not None
    assert manhattan_distance(tuple(initial)) <= res["steps"]
    ok, msg = validate_eight_puzzle_result(initial, res)
    assert ok is True, msg


def test_eight_puzzle_detects_unsolvable_boards() -> None:
    unsolvable = [1, 2, 3, 4, 5, 6, 8, 7, 0]
    assert is_solvable(unsolvable) is False
    res = solve_eight_puzzle(unsolvable)
    assert res["solvable"] is False
    assert res["moves"] is None
    assert res["states"] is None
    ok, msg = validate_eight_puzzle_result(unsolvable, res)
    assert ok is True, msg


def test_eight_puzzle_validator_rejects_tampered_moves() -> None:
    initial = [1, 2, 3, 4, 5, 6, 0, 7, 8]
    res = solve_eight_puzzle(initial)
    tampered = dict(res)
    tampered["moves"] = ["Left"]
    ok, _ = validate_eight_puzzle_result(initial, tampered)
    assert ok is False


def test_hanoi_uses_exact_two_pow_n_minus_1_moves() -> None:
    for n in range(1, 7):
        res = solve_hanoi(n)
        expected = (1 << n) - 1
        assert res["move_count"] == expected
        assert len(res["moves"]) == expected
        ok, msg = validate_hanoi_result(n, res)
        assert ok is True, msg


def test_hanoi_validator_rejects_illegal_disk_placement() -> None:
    res = solve_hanoi(2)
    tampered = dict(res)
    tampered["moves"] = [
        {"step": 1, "disk": 1, "from_peg": "A", "to_peg": "C"},
        {"step": 2, "disk": 2, "from_peg": "A", "to_peg": "C"},
        {"step": 3, "disk": 1, "from_peg": "C", "to_peg": "B"},
    ]
    ok, _ = validate_hanoi_result(2, tampered)
    assert ok is False


def test_wumpus_wins_when_gold_is_safely_reachable() -> None:
    res = run_wumpus_simulation(
        size=4,
        pits=[(2, 0), (2, 2), (3, 3)],
        wumpus=(0, 2),
        gold=(1, 2),
    )
    assert res["outcome"] == "won"
    assert res["has_gold"] is True
    assert res["alive"] is True
    ok, msg = validate_wumpus_result(res)
    assert ok is True, msg


def test_wumpus_retreats_safely_when_blocked_by_hazards() -> None:
    res = run_wumpus_simulation(
        size=4,
        pits=[(1, 0), (0, 1)],
        wumpus=(2, 2),
        gold=(3, 3),
    )
    assert res["outcome"] == "escaped_no_gold"
    assert res["alive"] is True
    assert res["has_gold"] is False
    ok, msg = validate_wumpus_result(res)
    assert ok is True, msg


def test_wumpus_agent_acts_only_on_percepts() -> None:
    # Two distinct hidden worlds that emit identical percepts near (0, 0)
    # because both have a pit at (1, 0) and pit/hazard blocking (0, 1).
    env1 = WumpusEnvironment(size=4, pits=[(1, 0), (0, 1)], wumpus=(3, 3), gold=(2, 2))
    env2 = WumpusEnvironment(size=4, pits=[(1, 0), (0, 1)], wumpus=(2, 3), gold=(3, 1))

    agent1 = WumpusAgent(size=4)
    agent2 = WumpusAgent(size=4)

    # Structurally verify the agent stores no environment reference.
    assert not hasattr(agent1, "env")
    assert not hasattr(agent1, "_pits")
    assert not hasattr(agent1, "_wumpus")
    assert not hasattr(agent1, "_gold")

    percept1 = env1.percepts_at((0, 0))
    percept2 = env2.percepts_at((0, 0))
    assert percept1 == percept2
    assert agent1.observe_and_decide((0, 0), percept1) == agent2.observe_and_decide(
        (0, 0), percept2
    )

    # Also verify percept-only behavior: feeding identical custom percept sequence
    # determines identical decisions regardless of any external world state.
    a = WumpusAgent(size=4)
    b = WumpusAgent(size=4)
    p_seq = [
        ((0, 0), {"stench": False, "breeze": False, "glitter": False, "bump": False, "scream": False}),
        ((1, 0), {"stench": False, "breeze": True, "glitter": False, "bump": False, "scream": False}),
    ]
    for pos, p in p_seq:
        assert a.observe_and_decide(pos, p) == b.observe_and_decide(pos, p)


def test_agent_routes_phase5_puzzles() -> None:
    out8 = respond("Solve 8-puzzle 1 2 3 4 5 6 0 7 8")
    assert out8["trace"]["tool"] == "puzzle.eight_puzzle"
    assert out8["trace"]["validated"] is True
    assert "2` move(s)" in out8["reply"]

    out_h = respond("Solve Towers of Hanoi with 4 disks")
    assert out_h["trace"]["tool"] == "puzzle.hanoi"
    assert out_h["trace"]["validated"] is True
    assert "15" in out_h["reply"]

    out_w = respond("Run Wumpus World simulation")
    assert out_w["trace"]["tool"] == "puzzle.wumpus"
    assert out_w["trace"]["validated"] is True
    assert "won" in out_w["reply"].lower()
