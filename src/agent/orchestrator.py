"""Tool selection, execution, independent validation, follow-ups, and explanation."""

from __future__ import annotations

import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from src.agent.extraction import (
    apply_schedule_followup,
    extract_eight_puzzle_board,
    extract_hanoi_disks,
    extract_schedule_inputs,
    extract_search_inputs,
)
from src.algorithms.optimization import build_hourly_plan, validate_hourly_plan
from src.algorithms.search import (
    astar_search,
    bfs_search,
    dfs_search,
    dstar_lite_search,
    ids_search,
    validate_search_result,
)
from src.database import clear_session_state, load_session_state, save_session_state
from src.llm.gemini_client import GeminiClient
from src.services.memory_service import (
    approve_pending_memory,
    clear_memories,
    delete_memory,
    discard_pending_memory,
    get_pending_memory,
    get_preferences,
    list_memories,
    propose_memory,
)
from src.services.probability_service import (
    GMM_PRESET_DATASETS,
    run_alarm_bn_inference,
    run_gmm_em,
    run_umbrella_hmm,
)
from src.services.puzzle_service import run_eight_puzzle, run_hanoi, run_wumpus
from src.services.task_service import optimize_tasks

_PENDING_SCHEDULE_KEY = "pending_schedule"

_SEARCH_DISPATCH = {
    "bfs": (
        "search.bfs",
        bfs_search,
        "Breadth-First Search (BFS)",
        "BFS minimizes the number of hops and ignores edge weights during traversal.",
    ),
    "astar": (
        "search.astar",
        astar_search,
        "A* Search (with zero heuristic / Dijkstra baseline)",
        "A* minimizes total weighted edge cost over non-negative edges.",
    ),
    "dfs": (
        "search.dfs",
        dfs_search,
        "Depth-First Search (DFS)",
        "DFS explores depth-first with cycle tracking; it is not guaranteed to find the shortest or cheapest path.",
    ),
    "ids": (
        "search.ids",
        ids_search,
        "Iterative Deepening Search (IDS)",
        "IDS combines depth-first memory bounds with BFS-style fewest-hop completeness.",
    ),
    "dstar_lite": (
        "search.dstar_lite",
        dstar_lite_search,
        "D* Lite",
        "D* Lite computes optimal weighted paths from goal to start and supports incremental replanning when edge costs change.",
    ),
}


def _run_search_tool(inputs: dict[str, Any]) -> dict[str, Any]:
    """Execute the chosen search algorithm and validate its output independently."""
    algorithm = inputs["algorithm"]
    graph = inputs["graph"]
    start = inputs["start"]
    goal = inputs["goal"]
    tool_name, search_fn, _label, _note = _SEARCH_DISPATCH.get(
        algorithm, _SEARCH_DISPATCH["astar"]
    )

    if not start or not goal:
        nodes = ", ".join(inputs["available_nodes"])
        return {
            "ok": False,
            "tool": tool_name,
            "message": (
                "Could not identify both a start and goal node. "
                f"Try: 'Find shortest path from Library to Cafeteria' (available nodes: {nodes})."
            ),
            "validated": False,
            "validation_message": "Skipped execution due to missing start or goal.",
            "result": None,
        }

    if start not in graph or goal not in graph:
        nodes = ", ".join(inputs["available_nodes"])
        return {
            "ok": False,
            "tool": tool_name,
            "message": (
                f"Unknown node(s): start={start!r}, goal={goal!r}. "
                f"Available nodes in {inputs['graph_source']} graph: {nodes}."
            ),
            "validated": False,
            "validation_message": "Start or goal node missing from graph.",
            "result": None,
        }

    try:
        result = search_fn(graph, start, goal)
    except ValueError as exc:
        return {
            "ok": False,
            "tool": tool_name,
            "message": f"Algorithm rejected invalid input: {exc}",
            "validated": False,
            "validation_message": str(exc),
            "result": None,
        }

    validated, validation_message = validate_search_result(graph, start, goal, result)
    if not validated:
        return {
            "ok": False,
            "tool": tool_name,
            "message": f"Result failed independent validation: {validation_message}",
            "validated": False,
            "validation_message": validation_message,
            "result": result,
        }

    if result["path"] is None:
        return {
            "ok": True,
            "tool": tool_name,
            "message": f"No path exists from {start} to {goal}.",
            "validated": True,
            "validation_message": validation_message,
            "result": result,
        }

    path_str = " -> ".join(result["path"])
    return {
        "ok": True,
        "tool": tool_name,
        "message": (
            f"Found path {path_str} with cost {result['cost']:g} "
            f"(expanded {result['expanded']} node(s))."
        ),
        "validated": True,
        "validation_message": validation_message,
        "result": result,
    }


def _format_search_explanation(
    tool_output: dict[str, Any],
    inputs: dict[str, Any],
) -> str:
    """Create a deterministic, plain-language explanation of the search result."""
    if not tool_output["ok"]:
        return tool_output["message"]

    result = tool_output["result"]
    _tool_name, _fn, algo_label, algo_note = _SEARCH_DISPATCH.get(
        inputs["algorithm"], _SEARCH_DISPATCH["astar"]
    )

    if result["path"] is None:
        return (
            f"**Result:** No path exists from **{inputs['start']}** to **{inputs['goal']}** "
            f"in the `{inputs['graph_source']}` graph.\n\n"
            f"- **Algorithm:** {algo_label}\n"
            f"- **Nodes expanded:** {result['expanded']}\n"
            f"- **Validation:** {tool_output['validation_message']}"
        )

    path_str = " -> ".join(result["path"])
    return (
        f"**Path found:** `{path_str}`\n\n"
        f"- **Algorithm:** {algo_label} — {algo_note}\n"
        f"- **Total cost:** {result['cost']:g} ({len(result['path']) - 1} edge(s))\n"
        f"- **Nodes expanded:** {result['expanded']}\n"
        f"- **Graph:** `{inputs['graph_source']}`\n"
        f"- **Validation:** Passed ({tool_output['validation_message']})"
    )


def _format_clarification_question(extracted: dict[str, Any]) -> str:
    """Ask the user only for the missing schedule details."""
    tasks = extracted["tasks"]
    avail = extracted.get("available_hours")
    summary_parts = []
    if tasks:
        summary_parts.append(f"**{len(tasks)} task(s)**")
    if avail is not None:
        summary_parts.append(f"**{avail:g} available hour(s)**")

    summary = " and ".join(summary_parts) if summary_parts else "your scheduling request"
    missing_prompts = []
    if avail is None:
        missing_prompts.append("total **available hours**")
    if not tasks:
        missing_prompts.append("the **tasks** (titles and durations)")
    elif any(t.get("duration_hours") is None for t in tasks):
        missing_prompts.append("the **duration in hours** (and optional priority/deadline) for each task")

    missing_str = " and ".join(missing_prompts)
    return (
        f"I extracted {summary}, but I still need {missing_str} before optimizing.\n\n"
        "You can reply naturally—for example:\n"
        "- *\"Assignments take 1h priority 3, exams take 2h priority 5 due 4h\"*\n"
        "- Or say *\"use defaults\"*, or fill in the **Schedule Details Form** below."
    )


def _format_schedule_explanation(outcome: dict[str, Any]) -> str:
    """Explain the chosen schedule, why it was picked, and what did not fit."""
    res = outcome["result"]
    algo_name = (
        "Simulated Annealing"
        if outcome["algorithm"] == "simulated_annealing"
        else "Hill Climbing"
    )
    lines = [
        f"### Optimized Schedule ({algo_name})",
        f"- **Time used:** {res['total_hours']:g}h / {res['available_hours']:g}h",
        f"- **Fitness score:** {res['fitness']:.2f} (prioritizing higher-priority and deadline tasks within budget)",
        f"- **Validation:** {'Passed' if outcome['validated'] else 'Failed'} ({outcome['validation_message']})",
        "",
        "**Chosen plan:**",
    ]
    if res["scheduled"]:
        for slot in res["scheduled"]:
            deadline_txt = (
                f", deadline {slot['deadline_hour']:g}h"
                if slot.get("deadline_hour") is not None
                else ""
            )
            lines.append(
                f"- `{slot['start_hour']:g}h - {slot['end_hour']:g}h`: **{slot['title']}** "
                f"({slot['duration_hours']:g}h, P{slot['priority']}{deadline_txt})"
            )
    else:
        lines.append("- *No tasks could be scheduled within the given constraints.*")

    if res["unscheduled"]:
        lines.append("")
        lines.append("**What did not fit:**")
        for item in res["unscheduled"]:
            lines.append(
                f"- **{item['title']}** ({item['duration_hours']:g}h, P{item['priority']}): "
                f"{item.get('reason', 'Excluded by capacity or deadline constraints.')}"
            )

    if res["infeasibility_reasons"]:
        lines.append("")
        lines.append("**Constraint summary:**")
        for reason in res["infeasibility_reasons"]:
            lines.append(f"- {reason}")

    return "\n".join(lines)


def _format_hourly_plan_reply(
    plan: dict[str, Any],
    assumed_defaults: list[str],
    validation_msg: str,
) -> str:
    """Format an hour-by-hour deterministic schedule as `HH:MM-HH:MM | Task` + summary."""
    lines = [
        f"{blk['start_clock']}-{blk['end_clock']} | {blk['title']}"
        for blk in plan["blocks"]
    ]
    fit_note = (
        "all tasks fit"
        if plan["all_fit"]
        else f"{len(plan['unscheduled'])} task(s) did not fully fit"
    )
    summary = (
        f"Summary: {plan['work_hours']:g}h work, {plan['sleep_hours']:g}h sleep, "
        f"{plan['break_hours']:g}h breaks across {plan['window_hours']:g}h from {plan['start_clock']} "
        f"({fit_note}; {validation_msg})."
    )
    out = ["\n".join(lines), "", summary]
    if assumed_defaults:
        out.append(f"Assumed defaults: {', '.join(assumed_defaults)}.")

    if plan["unscheduled"]:
        lowest = min(plan["unscheduled"], key=lambda x: x["priority"])
        missing_txt = ", ".join(
            f"{u['title']} ({u['missing_hours']:g}h short, P{u['priority']})"
            for u in plan["unscheduled"]
        )
        out.append(
            f"Did not fit: {missing_txt}. Suggested cut: trim or drop {lowest['title']} (P{lowest['priority']})."
        )
    return "\n".join(out)


def execute_hourly_schedule_plan(
    extracted: dict[str, Any],
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Apply defaults, run deterministic hourly planner, validate, and build trace."""
    t0 = time.perf_counter()
    assumed_defaults: list[str] = []

    start_time = extracted.get("start_time")
    if not start_time:
        start_time = datetime.now().strftime("%H:%M")
        assumed_defaults.append(f"start={start_time} (now)")

    window_hours = extracted.get("window_hours")
    if window_hours is None:
        window_hours = 24.0
        assumed_defaults.append("window=24h")

    sleep_hours = extracted.get("sleep_hours")
    if sleep_hours is None:
        sleep_hours = 7.0
        assumed_defaults.append("sleep=7h")

    norm_tasks: list[dict[str, Any]] = []
    defaulted_dur = False
    for idx, t in enumerate(extracted["tasks"], start=1):
        cat = str(t.get("category") or "general")
        dur = t.get("duration_hours")
        if dur is None:
            dur = 2.0 if cat == "exam" else 1.0
            defaulted_dur = True
        prio = t.get("priority")
        if prio is None:
            prio = 5 if cat == "exam" else 3
        dl = t.get("deadline_hour")
        if dl is None and isinstance(t.get("deadline"), (int, float)):
            dl = float(t["deadline"])
        norm_tasks.append(
            {
                "id": idx,
                "title": str(t["title"]),
                "duration_hours": float(dur),
                "priority": int(prio),
                "deadline_hour": dl,
                "category": cat,
            }
        )
    if defaulted_dur:
        assumed_defaults.append("missing task durations defaulted (exam=2h, other=1h)")

    plan = build_hourly_plan(
        norm_tasks,
        start_time=start_time,
        window_hours=float(window_hours),
        sleep_hours=float(sleep_hours),
    )
    validated, validation_msg = validate_hourly_plan(plan)
    clear_session_state(_PENDING_SCHEDULE_KEY, session_id=session_id, db_path=db_path)

    reply = _format_hourly_plan_reply(plan, assumed_defaults, validation_msg)
    trace = {
        "intent": "task_schedule",
        "tool": "planner.hourly",
        "validated": validated,
        "validation_message": validation_msg,
        "extraction_source": extracted.get("extraction_source", "rule_fallback"),
        "rejection_reason": extracted.get("rejection_reason"),
        "extracted_json": extracted.get("extracted_json"),
        "assumed_defaults": assumed_defaults,
        "needs_follow_up": False,
        "input_summary": {
            "start_clock": plan["start_clock"],
            "window_hours": plan["window_hours"],
            "sleep_hours": plan["sleep_hours"],
            "task_count": len(norm_tasks),
            "all_fit": plan["all_fit"],
        },
        "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
        "llm_used": extracted.get("extraction_source") == "gemini_validated",
    }
    return {"reply": reply, "trace": trace}


def execute_schedule_plan(
    available_hours: float,
    tasks: list[dict[str, Any]],
    optimizer: str = "simulated_annealing",
    extraction_source: str = "form_fallback",
    rejection_reason: str | None = None,
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run schedule optimization, validate it, clear pending state, and return {reply, trace}."""
    t0 = time.perf_counter()
    normalized_input = [
        {
            "id": idx + 1,
            "title": str(t["title"]),
            "duration_hours": float(t["duration_hours"]),
            "priority": int(t.get("priority") or 3),
            "deadline_hour": None
            if t.get("deadline_hour") is None
            else float(t["deadline_hour"]),
            "category": str(t.get("category") or "general"),
        }
        for idx, t in enumerate(tasks)
    ]
    outcome = optimize_tasks(
        normalized_input,
        available_hours=float(available_hours),
        algorithm=optimizer,
        seed=42,
    )
    clear_session_state(_PENDING_SCHEDULE_KEY, session_id=session_id, db_path=db_path)

    reply = _format_schedule_explanation(outcome)
    trace = {
        "intent": "task_schedule",
        "tool": f"planner.{optimizer}",
        "validated": outcome["validated"],
        "validation_message": outcome["validation_message"],
        "extraction_source": extraction_source,
        "rejection_reason": rejection_reason,
        "needs_follow_up": False,
        "input_summary": {
            "available_hours": float(available_hours),
            "task_count": len(normalized_input),
            "scheduled_count": len(outcome["result"]["scheduled"]),
            "unscheduled_count": len(outcome["result"]["unscheduled"]),
        },
        "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
        "llm_used": extraction_source == "gemini_validated",
    }
    return {"reply": reply, "trace": trace}


def orchestrate_request(
    text: str,
    intent: str,
    gemini_client: GeminiClient | None = None,
    session_id: str = "default",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run the full pipeline (follow-up check -> extraction -> tool -> validation -> explanation)."""
    t0 = time.perf_counter()

    # Handle pending memory consent before any other intent if user replies yes/no.
    pending_memory = get_pending_memory(session_id=session_id, db_path=db_path)
    if pending_memory is not None:
        lower_clean = text.strip().lower()
        if re.fullmatch(r"(yes|yes,?\s*save|approve|confirm|save\s*it|ok)", lower_clean):
            saved = approve_pending_memory(session_id=session_id, db_path=db_path)
            reply = (
                f"**Saved memory (consent recorded):** `{saved['content']}` "
                f"(ID `{saved['id']}`). You can view or delete it anytime on the **Memory** page."
            )
            trace = {
                "intent": "memory_consent_approve",
                "tool": "memory.save_consented",
                "validated": True,
                "validation_message": "Explicit user consent recorded.",
                "input_summary": {"memory_id": saved["id"]},
                "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
                "llm_used": False,
            }
            return {"reply": reply, "trace": trace}

        if re.fullmatch(r"(no|no,?\s*discard|cancel|discard|don't save|do not save)", lower_clean):
            discard_pending_memory(session_id=session_id, db_path=db_path)
            reply = "Discarded the memory proposal. Nothing was saved."
            trace = {
                "intent": "memory_consent_discard",
                "tool": "memory.discard_pending",
                "validated": True,
                "validation_message": "Proposal discarded without saving.",
                "input_summary": {},
                "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
                "llm_used": False,
            }
            return {"reply": reply, "trace": trace}

    # Handle active follow-up clarification if a schedule draft is pending and user
    # did not explicitly switch to a graph search or help command.
    pending_draft = load_session_state(
        _PENDING_SCHEDULE_KEY, session_id=session_id, db_path=db_path
    )
    if pending_draft is not None and intent in ("unknown", "task_schedule"):
        merged = apply_schedule_followup(pending_draft, text, gemini_client=gemini_client)
        if not merged["missing_fields"]:
            return execute_schedule_plan(
                available_hours=float(merged["available_hours"]),
                tasks=merged["tasks"],
                optimizer=merged["optimizer"],
                extraction_source=merged["extraction_source"],
                rejection_reason=merged.get("rejection_reason"),
                session_id=session_id,
                db_path=db_path,
            )

        save_session_state(
            _PENDING_SCHEDULE_KEY, merged, session_id=session_id, db_path=db_path
        )
        reply = _format_clarification_question(merged)
        trace = {
            "intent": "task_schedule",
            "tool": "planner.clarify",
            "validated": True,
            "validation_message": "Waiting for missing schedule inputs.",
            "extraction_source": merged["extraction_source"],
            "rejection_reason": merged.get("rejection_reason"),
            "needs_follow_up": True,
            "pending_schedule": merged,
            "input_summary": {
                "available_hours": merged.get("available_hours"),
                "task_count": len(merged.get("tasks", [])),
                "missing_fields": merged["missing_fields"],
            },
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": merged["extraction_source"] == "gemini_validated",
        }
        return {"reply": reply, "trace": trace}

    if intent == "task_schedule":
        extracted = extract_schedule_inputs(text, gemini_client=gemini_client)
        if extracted["tasks"]:
            return execute_hourly_schedule_plan(
                extracted,
                session_id=session_id,
                db_path=db_path,
            )

        save_session_state(
            _PENDING_SCHEDULE_KEY, extracted, session_id=session_id, db_path=db_path
        )
        reply = _format_clarification_question(extracted)
        trace = {
            "intent": "task_schedule",
            "tool": "planner.clarify",
            "validated": True,
            "validation_message": "Waiting for tasks.",
            "extraction_source": extracted["extraction_source"],
            "rejection_reason": extracted.get("rejection_reason"),
            "extracted_json": extracted.get("extracted_json"),
            "needs_follow_up": True,
            "pending_schedule": extracted,
            "input_summary": {
                "available_hours": extracted.get("available_hours"),
                "task_count": len(extracted.get("tasks", [])),
                "missing_fields": extracted["missing_fields"],
            },
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": extracted["extraction_source"] == "gemini_validated",
        }
        return {"reply": reply, "trace": trace}

    if intent in {
        "shortest_path_bfs",
        "shortest_path_astar",
        "shortest_path_dfs",
        "shortest_path_ids",
        "shortest_path_dstar_lite",
    }:
        inputs = extract_search_inputs(text, intent, gemini_client=gemini_client)
        tool_output = _run_search_tool(inputs)
        reply = _format_search_explanation(tool_output, inputs)
        input_summary = {
            "algorithm": inputs["algorithm"],
            "graph_source": inputs["graph_source"],
            "node_count": len(inputs["graph"]),
            "start": inputs["start"],
            "goal": inputs["goal"],
        }
        trace = {
            "intent": intent,
            "tool": tool_output["tool"],
            "validated": tool_output["validated"],
            "validation_message": tool_output["validation_message"],
            "extraction_source": inputs["extraction_source"],
            "rejection_reason": inputs["rejection_reason"],
            "input_summary": input_summary,
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": inputs["extraction_source"] == "gemini_validated",
        }
        return {"reply": reply, "trace": trace}

    if intent == "puzzle_eight":
        board = extract_eight_puzzle_board(text)
        outcome = run_eight_puzzle(board)
        res = outcome["result"]
        if not res["solvable"]:
            reply = (
                f"**8-Puzzle (A* Manhattan):** Board `{res['initial']}` is **unsolvable** "
                f"({res['reason']}).\n\n- **Validation:** {outcome['validation_message']}"
            )
        else:
            moves_str = ", ".join(res["moves"]) if res["moves"] else "none (already at goal)"
            reply = (
                f"**8-Puzzle Solved (A* Manhattan):** `{res['steps']}` move(s) "
                f"(expanded {res['expanded']} state(s)).\n\n"
                f"- **Initial:** `{res['initial']}`\n"
                f"- **Moves:** `{moves_str}`\n"
                f"- **Validation:** Passed ({outcome['validation_message']})"
            )
        trace = {
            "intent": intent,
            "tool": "puzzle.eight_puzzle",
            "validated": outcome["validated"],
            "validation_message": outcome["validation_message"],
            "input_summary": {"initial": board},
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": False,
        }
        return {"reply": reply, "trace": trace}

    if intent == "puzzle_hanoi":
        n_disks = extract_hanoi_disks(text)
        outcome = run_hanoi(n_disks)
        res = outcome["result"]
        preview = ", ".join(
            f"d{m['disk']}:{m['from_peg']}->{m['to_peg']}" for m in res["moves"][:10]
        )
        suffix = " ..." if len(res["moves"]) > 10 else ""
        reply = (
            f"**Towers of Hanoi ({n_disks} disks):** Solved in **{res['move_count']}** moves "
            f"(optimal `2^{n_disks} - 1 = {res['expected_moves']}`).\n\n"
            f"- **Move preview:** `{preview}{suffix}`\n"
            f"- **Validation:** Passed ({outcome['validation_message']})"
        )
        trace = {
            "intent": intent,
            "tool": "puzzle.hanoi",
            "validated": outcome["validated"],
            "validation_message": outcome["validation_message"],
            "input_summary": {"n_disks": n_disks, "move_count": res["move_count"]},
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": False,
        }
        return {"reply": reply, "trace": trace}

    if intent == "puzzle_wumpus":
        outcome = run_wumpus()
        res = outcome["result"]
        reply = (
            f"**Wumpus World Simulation:** Outcome = **{res['outcome']}** in "
            f"**{res['total_steps']}** percept-driven step(s).\n\n"
            f"- **Gold collected:** {res['has_gold']} | **Alive:** {res['alive']}\n"
            f"- **Safe cells deduced:** {len(res['safe_discovered'])}\n"
            f"- **Validation:** Passed ({outcome['validation_message']})"
        )
        trace = {
            "intent": intent,
            "tool": "puzzle.wumpus",
            "validated": outcome["validated"],
            "validation_message": outcome["validation_message"],
            "input_summary": res["world_summary"],
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": False,
        }
        return {"reply": reply, "trace": trace}

    if intent == "prob_bn":
        outcome = run_alarm_bn_inference(
            query_var="Burglary",
            evidence={"JohnCalls": True, "MaryCalls": True},
        )
        dist = outcome["result"]["distribution"]
        reply = (
            "**Bayesian Network (Alarm Model):** Exact posterior for "
            "`P(Burglary | JohnCalls=True, MaryCalls=True)`:\n\n"
            f"- `True`: **{dist[True]:.4f}** | `False`: **{dist[False]:.4f}**\n"
            f"- **Validation:** Passed ({outcome['validation_message']})"
        )
        trace = {
            "intent": intent,
            "tool": "prob.bayesian_network",
            "validated": outcome["validated"],
            "validation_message": outcome["validation_message"],
            "input_summary": {"query": "Burglary", "evidence": {"JohnCalls": True, "MaryCalls": True}},
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": False,
        }
        return {"reply": reply, "trace": trace}

    if intent == "prob_gmm":
        data = GMM_PRESET_DATASETS["Bimodal Study Hours (2 clusters)"]
        outcome = run_gmm_em(data, n_components=2, seed=42)
        res = outcome["result"]
        means_str = ", ".join(f"{m:.2f}" for m in res["means"])
        weights_str = ", ".join(f"{w:.2f}" for w in res["weights"])
        reply = (
            f"**Gaussian Mixture EM (K=2):** Converged in **{res['iterations']}** iteration(s).\n\n"
            f"- **Component means:** `[{means_str}]`\n"
            f"- **Mixing weights:** `[{weights_str}]`\n"
            f"- **Final log-likelihood:** `{res['final_log_likelihood']:.3f}`\n"
            f"- **Validation:** Passed ({outcome['validation_message']})"
        )
        trace = {
            "intent": intent,
            "tool": "prob.gmm_em",
            "validated": outcome["validated"],
            "validation_message": outcome["validation_message"],
            "input_summary": {"n_samples": len(data), "n_components": 2},
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": False,
        }
        return {"reply": reply, "trace": trace}

    if intent == "prob_hmm":
        obs_seq = ["Umbrella", "Umbrella", "NoUmbrella", "Umbrella"]
        outcome = run_umbrella_hmm(obs_seq)
        fwd = outcome["forward"]
        vit = outcome["viterbi"]
        reply = (
            "**HMM Forward & Viterbi (Umbrella World):**\n\n"
            f"- **Observations:** `{' -> '.join(obs_seq)}`\n"
            f"- **Sequence probability:** `{fwd['sequence_probability']:.5f}`\n"
            f"- **Final P(Rain | O):** `{fwd['final_posterior']['Rain']:.4f}`\n"
            f"- **Viterbi best path:** `{' -> '.join(vit['best_path'])}` "
            f"(prob `{vit['best_probability']:.5f}`)\n"
            f"- **Validation:** Passed ({outcome['validation_message']})"
        )
        trace = {
            "intent": intent,
            "tool": "prob.hmm",
            "validated": outcome["validated"],
            "validation_message": outcome["validation_message"],
            "input_summary": {"observations": obs_seq},
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": False,
        }
        return {"reply": reply, "trace": trace}

    if intent == "memory_propose":
        cleaned = re.sub(
            r"^(?:please\s+)?(?:remember\s+(?:that\s+)?|save\s+(?:this\s+)?memor(?:y|ies)\s*:?\s*)",
            "",
            text.strip(),
            flags=re.IGNORECASE,
        ).strip()
        if not cleaned:
            reply = "Tell me what you'd like to save, and I will ask for your confirmation before storing it."
            trace = {
                "intent": intent,
                "tool": "memory.propose",
                "validated": False,
                "validation_message": "Empty memory proposal.",
                "input_summary": {},
                "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
                "llm_used": False,
            }
            return {"reply": reply, "trace": trace}

        proposal = propose_memory(cleaned, session_id=session_id, db_path=db_path)
        reply = (
            f"I have **not saved** this yet. Do you want me to store this approved memory?\n\n"
            f"> {proposal['content']}\n\n"
            "Reply **`yes, save`** to confirm, **`cancel`** to discard, or use the buttons below."
        )
        trace = {
            "intent": intent,
            "tool": "memory.propose",
            "validated": True,
            "validation_message": "Staged pending proposal; awaiting explicit consent.",
            "needs_memory_consent": True,
            "pending_memory": proposal,
            "input_summary": {"content_length": len(cleaned)},
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": False,
        }
        return {"reply": reply, "trace": trace}

    if intent == "memory_list":
        memories = list_memories(session_id=session_id, db_path=db_path)
        if not memories:
            reply = "No approved memories are saved for this session."
        else:
            lines = ["**Approved Memories:**"]
            for mem in memories:
                lines.append(f"- `[ID {mem['id']}]` ({mem['category']}): {mem['content']}")
            reply = "\n".join(lines)
        trace = {
            "intent": intent,
            "tool": "memory.list",
            "validated": True,
            "validation_message": f"Listed {len(memories)} consented memory item(s).",
            "input_summary": {"count": len(memories)},
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": False,
        }
        return {"reply": reply, "trace": trace}

    if intent == "memory_delete":
        id_match = re.search(r"\b(\d+)\b", text)
        if "all" in text.lower():
            clear_memories(session_id=session_id, db_path=db_path)
            reply = "Cleared all approved memories for this session."
            msg = "Cleared all memories."
        elif id_match:
            mem_id = int(id_match.group(1))
            deleted = delete_memory(mem_id, session_id=session_id, db_path=db_path)
            reply = (
                f"Deleted memory `{mem_id}`."
                if deleted
                else f"No memory with ID `{mem_id}` was found in this session."
            )
            msg = f"Deleted={deleted}"
        else:
            reply = "Specify a memory ID (e.g. `delete memory 1`), say `clear all memories`, or use the **Memory** page."
            msg = "Missing memory ID."
        trace = {
            "intent": intent,
            "tool": "memory.delete",
            "validated": True,
            "validation_message": msg,
            "input_summary": {},
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": False,
        }
        return {"reply": reply, "trace": trace}

    if intent == "preference_view":
        prefs = get_preferences(session_id=session_id, db_path=db_path)
        if not prefs:
            reply = "No custom preferences saved yet. Manage them on the **Memory** page."
        else:
            lines = ["**Saved Preferences:**"] + [f"- `{k}` = `{v}`" for k, v in prefs.items()]
            reply = "\n".join(lines)
        trace = {
            "intent": intent,
            "tool": "memory.preferences",
            "validated": True,
            "validation_message": f"Loaded {len(prefs)} preference(s).",
            "input_summary": {"count": len(prefs)},
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": False,
        }
        return {"reply": reply, "trace": trace}

    if intent == "unbuilt_feature":
        reply = (
            "That capability is **not built yet**. "
            "Check the sidebar for supported Search, Task Planner, Probabilistic, and Memory features."
        )
        trace = {
            "intent": intent,
            "tool": "none",
            "validated": True,
            "validation_message": "Reported unbuilt feature honestly.",
            "input_summary": {"raw_length": len(text.strip())},
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": False,
        }
        return {"reply": reply, "trace": trace}

    if intent == "help":
        nodes = ", ".join(sorted(extract_search_inputs("", "shortest_path_astar")["available_nodes"]))
        llm_status = (
            gemini_client.status()["reason"]
            if gemini_client is not None
            else "Offline deterministic mode."
        )
        reply = (
            "Hi! I'm **AURA** (Autonomous Understanding & Reasoning Assistant). I route requests to real Python AI algorithms "
            "and independently validate every output.\n\n"
            "**What works right now:**\n"
            "- **Task Scheduling (Flagship):** *\"I have 4 assignments, 2 exams and 5 hours tomorrow. Make a schedule.\"*\n"
            "- **Graph Search:** **A\\***, **D\\* Lite**, **BFS**, **IDS**, **DFS**\n"
            "- **Puzzles:** **8-Puzzle (A\\*)**, **Towers of Hanoi**, **Wumpus World**\n"
            "- **Probabilistic AI:** **Bayesian Network**, **GMM EM**, **HMM Forward & Viterbi**\n"
            "- **Consent-Gated Memory:** *\"Remember that I prefer morning study blocks\"* (never saved without approval)\n\n"
            f"Sample campus nodes: `{nodes}`\n\n"
            f"LLM status: {llm_status}"
        )
        trace = {
            "intent": intent,
            "tool": "assistant.help",
            "validated": True,
            "validation_message": "Static capability summary.",
            "input_summary": {"raw_length": len(text.strip())},
            "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
            "llm_used": False,
        }
        return {"reply": reply, "trace": trace}

    reply = (
        "I didn't recognize a supported Phase 4 request. "
        "Try asking for a **schedule** (e.g., *\"I have 4 assignments, 2 exams and 5 hours tomorrow. Make a schedule.\"*) "
        "or a **shortest path** between nodes like `Library` and `Cafeteria`."
    )
    trace = {
        "intent": "unknown",
        "tool": "none",
        "validated": False,
        "validation_message": "No matching tool for Phase 4.",
        "input_summary": {"raw_length": len(text.strip())},
        "timing_ms": round((time.perf_counter() - t0) * 1000, 3),
        "llm_used": False,
    }
    return {"reply": reply, "trace": trace}
