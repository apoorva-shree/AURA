"""Phase 8 release checks: benchmarks, held-out intent eval, secret safety, and no eval/exec."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

from scripts.run_benchmarks import (
    INTENT_EVAL_PATH,
    RESULTS_JSON_PATH,
    benchmark_optimizers_30_seeds,
    benchmark_search,
    evaluate_intents,
)

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_held_out_intent_dataset_has_at_least_100_unique_sentences() -> None:
    dataset = json.loads(INTENT_EVAL_PATH.read_text(encoding="utf-8"))
    assert len(dataset) >= 100
    unique_texts = {item["text"].strip().lower() for item in dataset}
    assert len(unique_texts) == len(dataset)

    measured = evaluate_intents()
    saved = json.loads(RESULTS_JSON_PATH.read_text(encoding="utf-8"))["intent_evaluation"]
    assert measured["dataset_size"] == saved["dataset_size"] >= 100
    assert measured["correct"] == saved["correct"]
    assert measured["accuracy_pct"] == saved["accuracy_pct"] >= 85.0


def test_benchmarks_30_seeds_and_search_match_saved_report() -> None:
    saved = json.loads(RESULTS_JSON_PATH.read_text(encoding="utf-8"))

    opt = benchmark_optimizers_30_seeds()
    assert opt["seeds"] == 30
    assert opt["hill_climbing"]["validated_runs"] == 30
    assert opt["simulated_annealing"]["validated_runs"] == 30
    assert opt["hill_climbing"]["mean_fitness"] == saved["optimizer_30_seed_benchmark"]["hill_climbing"]["mean_fitness"]
    assert opt["simulated_annealing"]["mean_fitness"] == saved["optimizer_30_seed_benchmark"]["simulated_annealing"]["mean_fitness"]

    search = benchmark_search()
    assert all(row["validated"] for row in search["runs"])
    assert search["dstar_replan_vs_astar"]["costs_match"] is True


def test_no_secrets_and_no_eval_exec_calls() -> None:
    gitignore_text = (ROOT_DIR / ".gitignore").read_text(encoding="utf-8")
    assert ".env" in gitignore_text

    key_pattern = re.compile(r"AIza[0-9A-Za-z\-_]{20,}")
    scan_dirs = [
        ROOT_DIR / "src",
        ROOT_DIR / "pages",
        ROOT_DIR / "scripts",
        ROOT_DIR / "tests",
    ]
    py_files = [ROOT_DIR / "app.py"]
    for folder in scan_dirs:
        py_files.extend(folder.rglob("*.py"))

    for py_file in py_files:
        text = py_file.read_text(encoding="utf-8")
        assert not key_pattern.search(text), f"Potential API key found in {py_file}"

        if py_file.is_relative_to(ROOT_DIR / "src") or py_file.is_relative_to(ROOT_DIR / "pages") or py_file == ROOT_DIR / "app.py":
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    assert node.func.id not in {"eval", "exec"}, (
                        f"Forbidden {node.func.id}() call in {py_file}"
                    )
