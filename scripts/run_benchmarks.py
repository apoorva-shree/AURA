"""Reproducible benchmark & evaluation suite for AURA (Phase 8)."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.agent.extraction import DEFAULT_SAMPLE_GRAPH
from src.agent.intent import classify_intent
from src.algorithms.optimization import (
    hill_climbing_schedule,
    simulated_annealing_schedule,
    validate_schedule_result,
)
from src.algorithms.search import (
    DStarLite,
    astar_search,
    bfs_search,
    dfs_search,
    dstar_lite_search,
    ids_search,
    validate_search_result,
)

INTENT_EVAL_PATH = ROOT_DIR / "docs" / "benchmarks" / "intent_eval_set.json"
RESULTS_JSON_PATH = ROOT_DIR / "docs" / "benchmarks" / "latest_results.json"
BENCHMARKS_MD_PATH = ROOT_DIR / "docs" / "BENCHMARKS.md"


def _build_grid_graph(rows: int = 5, cols: int = 5) -> dict[str, dict[str, float]]:
    """Build a deterministic directed weighted 5x5 grid graph (25 nodes)."""
    graph: dict[str, dict[str, float]] = {}
    for r in range(rows):
        for c in range(cols):
            u = f"N{r}_{c}"
            edges: dict[str, float] = {}
            if r + 1 < rows:
                edges[f"N{r + 1}_{c}"] = float(1 + ((r + c) % 4))
            if c + 1 < cols:
                edges[f"N{r}_{c + 1}"] = float(2 + ((r * 2 + c) % 5))
            if r - 1 >= 0:
                edges[f"N{r - 1}_{c}"] = float(2 + ((r + c) % 3))
            if c - 1 >= 0:
                edges[f"N{r}_{c - 1}"] = float(3 + ((r + c) % 3))
            graph[u] = edges
    return graph


def evaluate_intents(eval_path: Path = INTENT_EVAL_PATH) -> dict[str, Any]:
    """Evaluate rule-based classify_intent on >=100 held-out labelled sentences."""
    dataset = json.loads(eval_path.read_text(encoding="utf-8"))
    total = len(dataset)
    correct = 0
    errors: list[dict[str, str]] = []
    per_intent: dict[str, dict[str, int]] = {}

    for item in dataset:
        text = item["text"]
        expected = item["intent"]
        predicted = classify_intent(text)
        bucket = per_intent.setdefault(expected, {"total": 0, "correct": 0})
        bucket["total"] += 1
        if predicted == expected:
            correct += 1
            bucket["correct"] += 1
        else:
            errors.append(
                {"text": text, "expected": expected, "predicted": predicted}
            )

    accuracy = round((correct / total) * 100.0, 2) if total else 0.0
    per_intent_summary = {
        label: {
            "correct": counts["correct"],
            "total": counts["total"],
            "accuracy_pct": round((counts["correct"] / counts["total"]) * 100.0, 2),
        }
        for label, counts in sorted(per_intent.items())
    }

    return {
        "dataset_size": total,
        "correct": correct,
        "accuracy_pct": accuracy,
        "per_intent": per_intent_summary,
        "misclassified": errors,
    }


def benchmark_search() -> dict[str, Any]:
    """Benchmark BFS, A*, DFS, IDS, and D* Lite on campus and 5x5 grid graphs."""
    grid_graph = _build_grid_graph(5, 5)
    scenarios = [
        ("campus_6_nodes", DEFAULT_SAMPLE_GRAPH, "Library", "Cafeteria"),
        ("grid_25_nodes", grid_graph, "N0_0", "N4_4"),
    ]
    algos = {
        "bfs": bfs_search,
        "astar": astar_search,
        "dfs": dfs_search,
        "ids": ids_search,
        "dstar_lite": dstar_lite_search,
    }

    rows: list[dict[str, Any]] = []
    for scenario_name, graph, start, goal in scenarios:
        for algo_name, fn in algos.items():
            t0 = time.perf_counter()
            res = fn(graph, start, goal)
            runtime_ms = round((time.perf_counter() - t0) * 1000.0, 4)
            validated, _msg = validate_search_result(graph, start, goal, res)
            rows.append(
                {
                    "scenario": scenario_name,
                    "algorithm": algo_name,
                    "path_length_edges": len(res["path"]) - 1 if res["path"] else None,
                    "cost": res["cost"],
                    "expanded": res["expanded"],
                    "runtime_ms": runtime_ms,
                    "validated": validated,
                }
            )

    # Incremental D* Lite replanning vs fresh A* after an edge cost spike
    planner = DStarLite(DEFAULT_SAMPLE_GRAPH, "Library", "Cafeteria")
    planner.compute_shortest_path()
    t_d0 = time.perf_counter()
    planner.update_edge_cost("Hostel", "Cafeteria", 25.0)
    replan_res = planner.replan()
    dstar_replan_ms = round((time.perf_counter() - t_d0) * 1000.0, 4)

    updated_graph = planner.current_graph()
    t_a0 = time.perf_counter()
    fresh_astar = astar_search(updated_graph, "Library", "Cafeteria")
    fresh_astar_ms = round((time.perf_counter() - t_a0) * 1000.0, 4)

    replan_ok, _ = validate_search_result(updated_graph, "Library", "Cafeteria", replan_res)
    fresh_ok, _ = validate_search_result(updated_graph, "Library", "Cafeteria", fresh_astar)

    return {
        "runs": rows,
        "dstar_replan_vs_astar": {
            "dstar_cost": replan_res["cost"],
            "dstar_expanded": replan_res["expanded"],
            "dstar_runtime_ms": dstar_replan_ms,
            "dstar_validated": replan_ok,
            "fresh_astar_cost": fresh_astar["cost"],
            "fresh_astar_expanded": fresh_astar["expanded"],
            "fresh_astar_runtime_ms": fresh_astar_ms,
            "fresh_astar_validated": fresh_ok,
            "costs_match": replan_res["cost"] == fresh_astar["cost"],
        },
    }


def benchmark_optimizers_30_seeds() -> dict[str, Any]:
    """Compare Hill Climbing vs Simulated Annealing over 30 fixed seeds (0..29)."""
    tasks = [
        {"id": 1, "title": "Algorithms Exam", "duration_hours": 2.5, "priority": 5, "deadline_hour": 4.0},
        {"id": 2, "title": "DBMS Exam", "duration_hours": 2.0, "priority": 5, "deadline_hour": 6.5},
        {"id": 3, "title": "OS Lab", "duration_hours": 1.5, "priority": 4, "deadline_hour": 5.0},
        {"id": 4, "title": "AI Project", "duration_hours": 2.0, "priority": 4, "deadline_hour": 7.5},
        {"id": 5, "title": "Networks HW", "duration_hours": 1.0, "priority": 3, "deadline_hour": 3.5},
        {"id": 6, "title": "Compiler Quiz", "duration_hours": 1.0, "priority": 4, "deadline_hour": 8.0},
        {"id": 7, "title": "Security Essay", "duration_hours": 1.5, "priority": 2, "deadline_hour": None},
        {"id": 8, "title": "Graphics Lab", "duration_hours": 1.5, "priority": 3, "deadline_hour": None},
        {"id": 9, "title": "Reading Notes", "duration_hours": 1.0, "priority": 1, "deadline_hour": None},
        {"id": 10, "title": "Review Slides", "duration_hours": 1.0, "priority": 2, "deadline_hour": 6.0},
    ]
    available_hours = 8.0
    seeds = list(range(30))

    hc_fitness: list[float] = []
    sa_fitness: list[float] = []
    hc_times: list[float] = []
    sa_times: list[float] = []
    hc_valid = 0
    sa_valid = 0
    sa_wins = 0
    hc_wins = 0
    ties = 0

    for seed in seeds:
        t0 = time.perf_counter()
        hc = hill_climbing_schedule(tasks, available_hours, seed=seed)
        hc_times.append((time.perf_counter() - t0) * 1000.0)
        if validate_schedule_result(tasks, available_hours, hc)[0]:
            hc_valid += 1
        hc_fitness.append(float(hc["fitness"]))

        t1 = time.perf_counter()
        sa = simulated_annealing_schedule(tasks, available_hours, seed=seed)
        sa_times.append((time.perf_counter() - t1) * 1000.0)
        if validate_schedule_result(tasks, available_hours, sa)[0]:
            sa_valid += 1
        sa_fitness.append(float(sa["fitness"]))

        if sa["fitness"] > hc["fitness"] + 1e-9:
            sa_wins += 1
        elif hc["fitness"] > sa["fitness"] + 1e-9:
            hc_wins += 1
        else:
            ties += 1

    def _stats(vals: list[float], times: list[float], valid_count: int) -> dict[str, Any]:
        return {
            "mean_fitness": round(statistics.mean(vals), 3),
            "median_fitness": round(statistics.median(vals), 3),
            "stdev_fitness": round(statistics.stdev(vals), 3),
            "min_fitness": round(min(vals), 3),
            "max_fitness": round(max(vals), 3),
            "mean_runtime_ms": round(statistics.mean(times), 3),
            "validated_runs": valid_count,
            "total_runs": len(seeds),
        }

    return {
        "seeds": len(seeds),
        "available_hours": available_hours,
        "task_count": len(tasks),
        "hill_climbing": _stats(hc_fitness, hc_times, hc_valid),
        "simulated_annealing": _stats(sa_fitness, sa_times, sa_valid),
        "comparison": {
            "sa_wins": sa_wins,
            "hc_wins": hc_wins,
            "ties": ties,
        },
    }


def render_markdown_report(results: dict[str, Any]) -> str:
    """Format measured benchmark outputs into docs/BENCHMARKS.md."""
    intent = results["intent_evaluation"]
    search = results["search_benchmark"]
    opt = results["optimizer_30_seed_benchmark"]

    lines = [
        "# AURA Measured Benchmarks",
        "",
        "Generated directly by `scripts/run_benchmarks.py`.",
        "",
        "## 1. Held-Out Intent Classification Evaluation",
        "",
        f"- **Dataset size:** {intent['dataset_size']} labelled sentences (held out from rule writing)",
        f"- **Correct:** {intent['correct']} / {intent['dataset_size']}",
        f"- **Accuracy:** **{intent['accuracy_pct']}%**",
        "",
    ]
    if intent["misclassified"]:
        lines.append("**Misclassified examples:**")
        for err in intent["misclassified"]:
            lines.append(
                f"- `{err['text']}` — expected `{err['expected']}`, predicted `{err['predicted']}`"
            )
        lines.append("")

    lines.extend(
        [
            "## 2. Search Algorithm Benchmarks",
            "",
            "| Scenario | Algorithm | Edges | Cost | Expanded | Runtime (ms) | Validated |",
            "|---|---|---:|---:|---:|---:|---|",
        ]
    )
    for row in search["runs"]:
        lines.append(
            f"| {row['scenario']} | {row['algorithm']} | {row['path_length_edges']} | "
            f"{row['cost']} | {row['expanded']} | {row['runtime_ms']} | {row['validated']} |"
        )

    replan = search["dstar_replan_vs_astar"]
    lines.extend(
        [
            "",
            "**D\\* Lite Replan vs Fresh A\\* (after `Hostel -> Cafeteria` cost changed from 2 to 25):**",
            f"- D\\* Lite: cost `{replan['dstar_cost']}`, expanded `{replan['dstar_expanded']}`, "
            f"runtime `{replan['dstar_runtime_ms']} ms`, validated `{replan['dstar_validated']}`",
            f"- Fresh A\\*: cost `{replan['fresh_astar_cost']}`, expanded `{replan['fresh_astar_expanded']}`, "
            f"runtime `{replan['fresh_astar_runtime_ms']} ms`, validated `{replan['fresh_astar_validated']}`",
            f"- Costs match: `{replan['costs_match']}`",
            "",
            f"## 3. Hill Climbing vs Simulated Annealing ({opt['seeds']} Fixed Seeds: `0..29`)",
            "",
            f"Problem: {opt['task_count']} tasks with priorities and deadlines under `{opt['available_hours']}h` budget.",
            "",
            "| Metric | Hill Climbing | Simulated Annealing |",
            "|---|---:|---:|",
            f"| Mean Fitness | {opt['hill_climbing']['mean_fitness']} | {opt['simulated_annealing']['mean_fitness']} |",
            f"| Median Fitness | {opt['hill_climbing']['median_fitness']} | {opt['simulated_annealing']['median_fitness']} |",
            f"| Std Dev Fitness | {opt['hill_climbing']['stdev_fitness']} | {opt['simulated_annealing']['stdev_fitness']} |",
            f"| Min / Max Fitness | {opt['hill_climbing']['min_fitness']} / {opt['hill_climbing']['max_fitness']} | "
            f"{opt['simulated_annealing']['min_fitness']} / {opt['simulated_annealing']['max_fitness']} |",
            f"| Mean Runtime (ms) | {opt['hill_climbing']['mean_runtime_ms']} | {opt['simulated_annealing']['mean_runtime_ms']} |",
            f"| Validated Runs | {opt['hill_climbing']['validated_runs']}/{opt['seeds']} | "
            f"{opt['simulated_annealing']['validated_runs']}/{opt['seeds']} |",
            "",
            f"**Head-to-head across {opt['seeds']} seeds:** Simulated Annealing won `{opt['comparison']['sa_wins']}`, "
            f"Hill Climbing won `{opt['comparison']['hc_wins']}`, Ties `{opt['comparison']['ties']}`.",
            "",
        ]
    )
    return "\n".join(lines)


def run_all_benchmarks(write_files: bool = True) -> dict[str, Any]:
    """Run all benchmarks and optionally persist JSON + Markdown outputs."""
    results = {
        "intent_evaluation": evaluate_intents(),
        "search_benchmark": benchmark_search(),
        "optimizer_30_seed_benchmark": benchmark_optimizers_30_seeds(),
    }
    if write_files:
        RESULTS_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
        RESULTS_JSON_PATH.write_text(
            json.dumps(results, indent=2), encoding="utf-8"
        )
        BENCHMARKS_MD_PATH.write_text(
            render_markdown_report(results), encoding="utf-8"
        )
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Run AURA Phase 8 benchmarks.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Run benchmarks in verification mode without modifying tracked files.",
    )
    args = parser.parse_args()

    results = run_all_benchmarks(write_files=not args.check)
    intent = results["intent_evaluation"]
    opt = results["optimizer_30_seed_benchmark"]
    replan = results["search_benchmark"]["dstar_replan_vs_astar"]

    print(
        f"Intent Eval: {intent['correct']}/{intent['dataset_size']} "
        f"({intent['accuracy_pct']}%)"
    )
    print(
        f"30-Seed HC vs SA: HC mean={opt['hill_climbing']['mean_fitness']} "
        f"vs SA mean={opt['simulated_annealing']['mean_fitness']} "
        f"(SA wins={opt['comparison']['sa_wins']}, HC wins={opt['comparison']['hc_wins']}, "
        f"ties={opt['comparison']['ties']})"
    )
    print(f"D* Lite Replan == Fresh A*: {replan['costs_match']}")

    if intent["dataset_size"] < 100:
        return 1
    if not replan["costs_match"]:
        return 1
    if opt["hill_climbing"]["validated_runs"] != 30 or opt["simulated_annealing"]["validated_runs"] != 30:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
