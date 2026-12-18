"""Reusable, technically accurate algorithm & model explanation registry."""

from __future__ import annotations

import html
from typing import TypedDict

import streamlit as st


class AlgorithmExplanation(TypedDict):
    title: str
    summary: str
    steps: list[str]
    best_for: str
    key_idea: str
    output: str


ALGORITHM_EXPLANATIONS: dict[str, AlgorithmExplanation] = {
    # --- Graph Search Algorithms (AI Playground) ---
    "A* (Weighted Optimal)": {
        "title": "A* Search — How it works",
        "summary": (
            "A* finds a lowest-cost weighted path by combining the exact cost already travelled g(n) "
            "with an estimated remaining cost h(n). In this playground without 2D coordinates, h(n) defaults "
            "to 0 (equivalent to Dijkstra's algorithm) so optimality is always guaranteed."
        ),
        "steps": [
            "Start at the source node with g(start) = 0 in a priority queue.",
            "Compute priority f(n) = g(n) + h(n) for each candidate node.",
            "Always expand the unvisited node with the smallest f(n).",
            "Stop when the goal node is popped from the queue—yielding the optimal weighted path.",
        ],
        "best_for": "Finding lowest-cost paths on graphs with non-negative edge weights.",
        "key_idea": "Actual path cost g(n) + admissible estimated future cost h(n).",
        "output": "Minimum-cost path, total edge weight, and nodes expanded.",
    },
    "BFS (Fewest Hops)": {
        "title": "Breadth-First Search (BFS) — How it works",
        "summary": (
            "BFS explores a graph level by level outward from the start node using a FIFO queue. "
            "It ignores edge weights while searching and returns the first path that reaches the goal."
        ),
        "steps": [
            "Place the start node into a first-in, first-out (FIFO) queue and mark it visited.",
            "Pop the oldest node and inspect all unvisited outgoing neighbors.",
            "Record parent pointers and enqueue each newly discovered neighbor.",
            "Stop immediately when the goal is discovered—giving the fewest-hop route.",
        ],
        "best_for": "Unweighted graphs or finding the route with the fewest edges.",
        "key_idea": "Level-order exploration guarantees minimum hop count in O(V + E).",
        "output": "Fewest-edge path (plus summed edge weights for reference).",
    },
    "DFS (Depth-First)": {
        "title": "Depth-First Search (DFS) — How it works",
        "summary": (
            "DFS plunges as deep as possible along one branch before backtracking using an explicit stack "
            "and a visited set so cycles never cause infinite loops."
        ),
        "steps": [
            "Push the start node onto a last-in, first-out (LIFO) stack.",
            "Pop the top node and stop if it matches the goal.",
            "Mark unvisited neighbors and push them onto the stack.",
            "Backtrack automatically whenever a branch hits a dead end.",
        ],
        "best_for": "Reachability checks, topological exploration, and memory-light traversal.",
        "key_idea": "Deep branch exploration with cycle tracking; does NOT optimize path cost or hops.",
        "output": "First valid path encountered along traversal order (or None if unreachable).",
    },
    "IDS (Iterative Deepening)": {
        "title": "Iterative Deepening Search (IDS) — How it works",
        "summary": (
            "IDS runs repeated depth-limited DFS passes with depth limits 0, 1, 2, ... and per-iteration "
            "depth pruning so cyclic graphs remain fast while finding the shallowest goal."
        ),
        "steps": [
            "Run a depth-limited search with limit L = 0, then L = 1, 2, etc.",
            "Block cycles along the active path and prune revisits at equal or greater depth.",
            "Stop early if no deeper frontier was cut off (proving unreachability).",
            "Return as soon as the goal is reached at the shallowest possible depth.",
        ],
        "best_for": "Finding fewest-hop paths with depth-first memory bounds.",
        "key_idea": "Combines DFS memory efficiency with BFS fewest-hop completeness.",
        "output": "Fewest-edge path plus cumulative nodes expanded across passes.",
    },
    "D* Lite (Incremental Shortest Path)": {
        "title": "D* Lite — How it works",
        "summary": (
            "D* Lite searches backward from the goal to the start, storing g and one-step lookahead rhs values. "
            "When an edge cost changes or gets blocked, it repairs only the affected subgraph instead of restarting."
        ),
        "steps": [
            "Initialize rhs(goal) = 0 and propagate shortest-cost estimates backward toward start.",
            "Expand inconsistent vertices (where g != rhs) in key order until start is consistent.",
            "When an edge changes cost, update its source vertex rhs and re-insert if inconsistent.",
            "Re-run the local repair loop to match a fresh A* shortest path.",
        ],
        "best_for": "Dynamic environments where edge weights change or paths become blocked.",
        "key_idea": "Incremental backward repair of inconsistent vertices (g vs rhs).",
        "output": "Optimal weighted path that matches a fresh A* run after edge edits.",
    },
    # --- Classical Puzzles (AI Playground) ---
    "8-Puzzle (A*)": {
        "title": "8-Puzzle with A* & Manhattan Distance — How it works",
        "summary": (
            "Before searching, AURA checks inversion-count parity to immediately detect unsolvable boards. "
            "For solvable boards, A* slides the blank tile using Manhattan distance as an admissible heuristic."
        ),
        "steps": [
            "Count tile inversions (ignoring 0) to verify parity matches the goal state.",
            "Compute Manhattan distance: sum of |row - goal_row| + |col - goal_col| for tiles 1..8.",
            "Expand board states in order of f(s) = moves_so_far + Manhattan(s).",
            "Verify every blank slide step-by-step against the goal board.",
        ],
        "best_for": "Optimal minimum-move solving of 3x3 sliding-tile puzzles.",
        "key_idea": "Parity invariant rejects impossible boards in O(1); Manhattan distance guarantees optimality.",
        "output": "Exact move sequence (Up/Down/Left/Right) or verified unsolvable status.",
    },
    "Towers of Hanoi": {
        "title": "Towers of Hanoi (Recursive) — How it works",
        "summary": (
            "Towers of Hanoi breaks an n-disk problem into moving n-1 smaller disks out of the way, "
            "moving the largest disk once, and placing the n-1 disks back on top."
        ),
        "steps": [
            "Recursively move the top n - 1 disks from Source to Auxiliary peg.",
            "Move the largest disk (disk n) directly from Source to Target peg.",
            "Recursively move the n - 1 disks from Auxiliary to Target peg.",
            "Simulate every move on peg stacks to confirm no larger disk sits on a smaller one.",
        ],
        "best_for": "Demonstrating recursive problem decomposition and exponential lower bounds.",
        "key_idea": "Optimal solution always requires exactly 2^n - 1 legal moves.",
        "output": "Complete validated step-by-step peg transfer table.",
    },
    "Wumpus World": {
        "title": "Wumpus World (Percept-Only Agent) — How it works",
        "summary": (
            "The agent has zero access to hidden pit, Wumpus, or gold coordinates. At each cell it receives "
            "only local Breeze, Stench, and Glitter percepts, deduces provably safe neighbors, and plans over safe cells."
        ),
        "steps": [
            "Observe local percepts (Breeze = adjacent pit, Stench = adjacent Wumpus, Glitter = gold).",
            "Mark neighbors as pit-free when Breeze is False and Wumpus-free when Stench is False.",
            "Plan the shortest path via BFS strictly through cells proven both pit-free and Wumpus-free.",
            "Grab gold on Glitter and return safely to (0, 0), or retreat safely if hazards block progress.",
        ],
        "best_for": "Knowledge-based logical deduction under partial observability.",
        "key_idea": "Strict environment/agent isolation: decisions depend solely on local percepts.",
        "output": "Step-by-step percepts, actions, deduced safe cells, and safety-verified outcome.",
    },
    # --- Probabilistic Reasoning Models ---
    "Bayesian Network": {
        "title": "Bayesian Network (Exact Enumeration) — How it works",
        "summary": (
            "Bayesian Networks represent conditional dependencies among variables using a Directed Acyclic Graph (DAG) "
            "and Conditional Probability Tables (CPTs). AURA computes exact posteriors P(Query | Evidence) by enumeration."
        ),
        "steps": [
            "Validate that the graph is acyclic and every CPT row sums to 1.0.",
            "Fix any observed evidence variables (e.g., JohnCalls=True, MaryCalls=True).",
            "Sum joint probabilities over all assignments of unobserved hidden variables.",
            "Normalize across query values so the resulting posterior sums to 1.0.",
        ],
        "best_for": "Causal probabilistic diagnosis and belief updating with partial evidence.",
        "key_idea": "Factorizing joint distributions into local conditional probability tables.",
        "output": "Normalized posterior probability distribution P(Query | Evidence).",
    },
    "Gaussian Mixture (EM)": {
        "title": "Gaussian Mixture Model (EM) — How it works",
        "summary": (
            "GMM assumes observations are drawn from K Gaussian bell curves. Expectation-Maximization (EM) "
            "alternates between estimating soft cluster memberships (E-step) and updating component parameters (M-step)."
        ),
        "steps": [
            "Initialize K component means (from data), equal weights, and regularized variances.",
            "E-step: compute log-sum-exp normalized responsibilities (membership probabilities per point).",
            "M-step: update weights, means, and variance-floored spreads using those responsibilities.",
            "Repeat until log-likelihood stops improving beyond tolerance—guaranteed non-decreasing.",
        ],
        "best_for": "Soft clustering and density estimation on multi-modal numeric data.",
        "key_idea": "Log-space E-step + variance regularization yield monotonic log-likelihood convergence.",
        "output": "Component weights, means, variances, density fit, and EM log-likelihood curve.",
    },
    "HMM (Forward & Viterbi)": {
        "title": "Hidden Markov Model (Forward & Viterbi) — How it works",
        "summary": (
            "An HMM models hidden states evolving over time that emit noisy observations. The Forward algorithm "
            "tracks belief distributions P(State_t | Observations_1:t), while Viterbi finds the single most likely state sequence."
        ),
        "steps": [
            "Validate start, transition, and emission distributions (every row sums to 1.0).",
            "Forward pass: propagate state beliefs step by step and multiply by emission likelihoods.",
            "Viterbi pass: maximize log-probabilities across transitions with backpointers.",
            "Backtrack from the highest final log-probability to recover the optimal hidden path.",
        ],
        "best_for": "Sequential state filtering and decoding from noisy time-series clues.",
        "key_idea": "Forward sums over all paths (beliefs); Viterbi maximizes over paths in log-space.",
        "output": "Sequence likelihood, per-step filtering posteriors, and Viterbi optimal path.",
    },
}


def get_algorithm_explanation(key: str) -> AlgorithmExplanation | None:
    """Return structured explanation metadata for a supported algorithm/model."""
    return ALGORITHM_EXPLANATIONS.get(key)


def render_algorithm_explanation(
    key: str,
    badge_text: str | None = None,
) -> None:
    """Render the Luminous Intelligence Algorithm Explanation Panel for the active choice."""
    info = get_algorithm_explanation(key)
    if info is None:
        return

    steps_html = "".join(f"<li>{html.escape(step)}</li>" for step in info["steps"])
    badge_html = (
        f'<span class="aura-pill aura-pill-lime" style="margin-left:auto;">{html.escape(badge_text)}</span>'
        if badge_text
        else ""
    )

    st.markdown(
        f"""
        <div class="aura-explain-card">
            <div style="display:flex;align-items:center;gap:0.6rem;flex-wrap:wrap;margin-bottom:0.35rem;">
                <div class="aura-explain-title" style="margin:0;">{html.escape(info['title'])}</div>
                {badge_html}
            </div>
            <p class="aura-explain-summary">{html.escape(info['summary'])}</p>
            <ol class="aura-explain-steps">{steps_html}</ol>
            <div class="aura-explain-meta">
                <div class="aura-meta-chip">
                    <strong>Best for</strong>
                    {html.escape(info['best_for'])}
                </div>
                <div class="aura-meta-chip">
                    <strong>Key idea</strong>
                    {html.escape(info['key_idea'])}
                </div>
                <div class="aura-meta-chip">
                    <strong>Output</strong>
                    {html.escape(info['output'])}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
