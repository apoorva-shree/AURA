"""Structured extraction (Gemini + schema validation + deterministic rule fallback)."""

from __future__ import annotations

import json
import re
from typing import Any

from src.agent.schemas import (
    ExtractedScheduleRequest,
    ExtractedSearchRequest,
    ExtractedTaskItem,
    parse_and_validate_model_json,
)
from src.llm.gemini_client import GeminiClient

# Built-in sample campus graph so path requests work out of the box.
DEFAULT_SAMPLE_GRAPH: dict[str, dict[str, float]] = {
    "Library": {"Gate": 5.0, "Lab": 2.0},
    "Gate": {"Library": 5.0, "Cafeteria": 6.0, "Auditorium": 4.0},
    "Lab": {"Library": 2.0, "Hostel": 2.0, "Auditorium": 5.0},
    "Hostel": {"Lab": 2.0, "Cafeteria": 2.0},
    "Auditorium": {"Gate": 4.0, "Lab": 5.0, "Cafeteria": 3.0},
    "Cafeteria": {"Gate": 6.0, "Hostel": 2.0, "Auditorium": 3.0},
}

_EDGE_PATTERN = re.compile(
    r"([A-Za-z0-9_]+)\s*(?:->|—|-)\s*([A-Za-z0-9_]+)\s*(?::|=)\s*([0-9]+(?:\.[0-9]+)?)"
)
_FROM_TO_PATTERN = re.compile(
    r"\bfrom\s+([A-Za-z0-9_]+)\s+to\s+([A-Za-z0-9_]+)\b",
    re.IGNORECASE,
)

_HOURS_BUDGET_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)\b(?:\s*(?:tomorrow|today|available|free|total|budget))?",
    re.IGNORECASE,
)
_COUNT_ASSIGNMENT_RE = re.compile(r"(\d+)\s+assignments?\b", re.IGNORECASE)
_COUNT_EXAM_RE = re.compile(r"(\d+)\s+exams?\b", re.IGNORECASE)
_COUNT_TASK_RE = re.compile(r"(\d+)\s+tasks?\b", re.IGNORECASE)

_INLINE_TASK_RE = re.compile(
    r"([A-Za-z0-9_ ]+?)\s*:\s*(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hours?)"
    r"(?:\s*(?:p|prio|priority)\s*(\d))?"
    r"(?:\s*(?:due|by|deadline)\s*(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hours?)?)?",
    re.IGNORECASE,
)

_CATEGORY_DETAIL_RE = re.compile(
    r"(assignments?|exams?|tasks?)\s*(?:take|are|is|:)?\s*(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hours?)"
    r"(?:\s*(?:,|and)?\s*(?:p|prio|priority)\s*(\d))?"
    r"(?:\s*(?:,|and)?\s*(?:due|by|deadline)\s*(?:hour\s*)?(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hours?)?)?",
    re.IGNORECASE,
)

_EACH_DETAIL_RE = re.compile(
    r"\beach\b[^.;\n]*?(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hours?)",
    re.IGNORECASE,
)

_INTENT_TO_ALGORITHM = {
    "shortest_path_bfs": "bfs",
    "shortest_path_dfs": "dfs",
    "shortest_path_ids": "ids",
    "shortest_path_dstar_lite": "dstar_lite",
    "shortest_path_astar": "astar",
}

_SEARCH_EXTRACTION_PROMPT = (
    "Extract a JSON object matching schema: "
    '{"algorithm": "bfs"|"astar"|"dfs"|"ids"|"dstar_lite", '
    '"start": string|null, "goal": string|null, '
    '"edges": [{"source": string, "target": string, "cost": number}]}. '
    "Return JSON only. Do not invent edges if none were specified."
)

_SCHEDULE_EXTRACTION_PROMPT = (
    "Extract a JSON object matching schema: "
    '{"start_time": "HH:MM"|null, "window_hours": number|null, "sleep_hours": number|null, '
    '"tasks": [{"title": string, "duration_hours": number|null, "priority": 1..5|null, '
    '"deadline": number|string|null, "category": "assignment"|"exam"|"study"|"general"}], '
    '"missing": [string]}. '
    "Handle English, Hinglish, and spelling typos (e.g. asignment->Assignment, ghante->hours). "
    "IMPORTANT: '8hrs to prep' or 'need 8hrs' is a TASK duration, NOT window_hours. "
    "Expand '2 assignments each 2hrs' into 2 separate task items ('Assignment 1', 'Assignment 2'). "
    "Default priority: exam=5, assignment=3. Return JSON only."
)


def parse_inline_graph(text: str) -> dict[str, dict[str, float]] | None:
    """Safely parse inline directed weighted edges like ``A->B:2, B->C:3``."""
    matches = list(_EDGE_PATTERN.finditer(text))
    if not matches:
        return None

    graph: dict[str, dict[str, float]] = {}
    for match in matches:
        u, v, raw_cost = match.group(1), match.group(2), match.group(3)
        cost = float(raw_cost)
        graph.setdefault(u, {})[v] = cost
        graph.setdefault(v, {})
    return graph


def _resolve_node_name(raw_name: str, graph: dict[str, dict[str, float]]) -> str:
    """Match node names case-insensitively against known graph nodes."""
    lower_map = {node.lower(): node for node in graph}
    return lower_map.get(raw_name.lower(), raw_name)


def extract_search_inputs(
    text: str,
    intent: str,
    gemini_client: GeminiClient | None = None,
) -> dict[str, Any]:
    """Extract graph, start, goal, and algorithm choice without using eval()."""
    extraction_source = "rule_fallback"
    rejection_reason: str | None = None

    if gemini_client is not None and gemini_client.is_configured():
        raw_json = gemini_client.extract_structured_json(text, _SEARCH_EXTRACTION_PROMPT)
        if raw_json is not None:
            parsed, err = parse_and_validate_model_json(raw_json, ExtractedSearchRequest)
            if parsed is not None:
                extraction_source = "gemini_validated"
                if parsed.edges:
                    graph: dict[str, dict[str, float]] = {}
                    for edge in parsed.edges:
                        graph.setdefault(edge.source, {})[edge.target] = float(edge.cost)
                        graph.setdefault(edge.target, {})
                    graph_source = "inline"
                else:
                    graph = DEFAULT_SAMPLE_GRAPH
                    graph_source = "sample_campus"

                start = _resolve_node_name(parsed.start, graph) if parsed.start else None
                goal = _resolve_node_name(parsed.goal, graph) if parsed.goal else None
                return {
                    "algorithm": _INTENT_TO_ALGORITHM.get(intent, parsed.algorithm),
                    "graph": graph,
                    "graph_source": graph_source,
                    "start": start,
                    "goal": goal,
                    "available_nodes": sorted(graph.keys()),
                    "extraction_source": extraction_source,
                    "rejection_reason": None,
                }
            extraction_source = "gemini_rejected_fallback"
            rejection_reason = err

    custom_graph = parse_inline_graph(text)
    graph = custom_graph if custom_graph is not None else DEFAULT_SAMPLE_GRAPH
    graph_source = "inline" if custom_graph is not None else "sample_campus"

    start = None
    goal = None

    from_to = _FROM_TO_PATTERN.search(text)
    if from_to:
        start = _resolve_node_name(from_to.group(1), graph)
        goal = _resolve_node_name(from_to.group(2), graph)
    elif custom_graph is None:
        found_nodes: list[tuple[int, str]] = []
        lower_text = text.lower()
        for node in graph:
            idx = lower_text.find(node.lower())
            if idx != -1:
                found_nodes.append((idx, node))
        found_nodes.sort(key=lambda item: item[0])
        if len(found_nodes) >= 2:
            start = found_nodes[0][1]
            goal = found_nodes[1][1]

    algorithm = _INTENT_TO_ALGORITHM.get(intent, "astar")

    return {
        "algorithm": algorithm,
        "graph": graph,
        "graph_source": graph_source,
        "start": start,
        "goal": goal,
        "available_nodes": sorted(graph.keys()),
        "extraction_source": extraction_source,
        "rejection_reason": rejection_reason,
    }


def _parse_clock_from_text(text: str) -> str | None:
    """Extract clock time such as '11am', '11:30 pm', or 'currently its 11am' as HH:MM."""
    m = re.search(
        r"(?:currently\s+(?:it'?s\s+)?|start(?:ing)?\s+(?:at\s+)?|from\s+|at\s+)?"
        r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b",
        text,
        re.IGNORECASE,
    )
    if not m:
        m2 = re.search(r"(?:currently|start|at)\s+(?:it'?s\s+)?\b(\d{1,2}):(\d{2})\b", text, re.IGNORECASE)
        if not m2:
            return None
        h, mn = int(m2.group(1)), int(m2.group(2))
        return f"{h:02d}:{mn:02d}" if 0 <= h < 24 and 0 <= mn < 60 else None
    h = int(m.group(1))
    mn = int(m.group(2) or 0)
    ampm = m.group(3).lower()
    if ampm == "pm" and h != 12:
        h += 12
    elif ampm == "am" and h == 12:
        h = 0
    if 0 <= h < 24 and 0 <= mn < 60:
        return f"{h:02d}:{mn:02d}"
    return None


def _extract_schedule_rule(text: str) -> ExtractedScheduleRequest:
    """Deterministic rule-based extractor for schedule requests (English/Hinglish/typos)."""
    optimizer = "hill_climbing" if "hill climbing" in text.lower() else "simulated_annealing"
    start_time = _parse_clock_from_text(text)

    inline_tasks: list[ExtractedTaskItem] = []
    # 1. Explicit "Title: 2h p5 due 4h" syntax
    for idx, match in enumerate(_INLINE_TASK_RE.finditer(text), start=1):
        title = match.group(1).strip(" ,.;-")
        if not title:
            title = f"Task {idx}"
        duration = float(match.group(2))
        prio = int(match.group(3)) if match.group(3) else 3
        deadline = float(match.group(4)) if match.group(4) else None
        lower_title = title.lower()
        category = (
            "exam"
            if "exam" in lower_title
            else "assignment"
            if "assign" in lower_title or "asign" in lower_title
            else "general"
        )
        inline_tasks.append(
            ExtractedTaskItem(
                title=title,
                duration_hours=duration,
                priority=max(1, min(5, prio)),
                deadline_hour=deadline,
                category=category,
            )
        )

    # 2. Natural-language clauses: exam prep duration & "2 X each 2hrs" (handles typos/Hinglish)
    if not inline_tasks:
        exam_prep_match = re.search(
            r"(?:exam|pariksha|test)[^.!?\n]{0,45}?(?:need|take|require|prep(?:are)?(?:\s+for)?)\s*"
            r"(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hours?|ghante)\b",
            text,
            re.IGNORECASE,
        )
        if exam_prep_match:
            inline_tasks.append(
                ExtractedTaskItem(
                    title="Exam prep",
                    duration_hours=float(exam_prep_match.group(1)),
                    priority=5,
                    category="exam",
                )
            )

        each_group_re = re.compile(
            r"\b(\d+)\s+(assignments?|asignments?|asignment|exams?|tasks?|projects?)\b"
            r"[^.!?\n]{0,40}?\beach\b[^.!?\n]{0,30}?(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hours?|ghante)\b",
            re.IGNORECASE,
        )
        for grp in each_group_re.finditer(text):
            count = min(int(grp.group(1)), 20)
            raw_noun = grp.group(2).lower()
            dur = float(grp.group(3))
            if raw_noun.startswith("exam"):
                base, prio, cat = "Exam", 5, "exam"
            elif "assign" in raw_noun or "asign" in raw_noun:
                base, prio, cat = "Assignment", 3, "assignment"
            elif raw_noun.startswith("project"):
                base, prio, cat = "Project", 4, "assignment"
            else:
                base, prio, cat = "Task", 3, "general"
            for i in range(1, count + 1):
                inline_tasks.append(
                    ExtractedTaskItem(
                        title=f"{base} {i}",
                        duration_hours=dur,
                        priority=prio,
                        category=cat,
                    )
                )

    # Extract window/available hours (avoid counting task durations like "8hrs to prep")
    window_hours: float | None = None
    window_match = re.search(
        r"(?:next|for\s+next|over\s+the\s+next|in\s+next)\s*(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h|ghante)\b",
        text,
        re.IGNORECASE,
    )
    if window_match:
        window_hours = float(window_match.group(1))
    else:
        explicit_budget = re.search(
            r"(?:available|budget|free|total)\s*(?:hours?|hrs?)?\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)?|"
            r"\b(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)\s*(?:tomorrow|today|available|free|budget)\b",
            text,
            re.IGNORECASE,
        )
        if explicit_budget:
            val = explicit_budget.group(1) or explicit_budget.group(2)
            window_hours = float(val)

    assign_match = re.search(r"(\d+)\s+(?:assignments?|asignments?|asignment)\b", text, re.IGNORECASE)
    exam_match = _COUNT_EXAM_RE.search(text)
    task_match = _COUNT_TASK_RE.search(text)

    assignment_count = int(assign_match.group(1)) if assign_match else None
    exam_count = int(exam_match.group(1)) if exam_match else None

    tasks: list[ExtractedTaskItem] = list(inline_tasks)
    if not tasks:
        if assignment_count:
            for i in range(1, min(assignment_count, 20) + 1):
                tasks.append(
                    ExtractedTaskItem(
                        title=f"Assignment {i}",
                        duration_hours=None,
                        priority=3,
                        deadline_hour=None,
                        category="assignment",
                    )
                )
        if exam_count:
            for i in range(1, min(exam_count, 20) + 1):
                tasks.append(
                    ExtractedTaskItem(
                        title=f"Exam {i}",
                        duration_hours=None,
                        priority=5,
                        deadline_hour=None,
                        category="exam",
                    )
                )
        if not tasks and task_match:
            cnt = min(int(task_match.group(1)), 20)
            for i in range(1, cnt + 1):
                tasks.append(
                    ExtractedTaskItem(
                        title=f"Task {i}",
                        duration_hours=None,
                        priority=3,
                        deadline_hour=None,
                        category="general",
                    )
                )

    missing: list[str] = []
    if not tasks:
        missing.append("tasks")

    return ExtractedScheduleRequest(
        start_time=start_time,
        window_hours=window_hours,
        sleep_hours=None,
        available_hours=window_hours,
        tasks=tasks,
        assignment_count=assignment_count,
        exam_count=exam_count,
        optimizer=optimizer,
        missing_fields=missing,
        missing=missing,
    )


def _expand_counts_if_needed(req: ExtractedScheduleRequest) -> list[dict[str, Any]]:
    """Expand count-only Gemini outputs into named draft tasks if tasks list is empty."""
    tasks = [t.model_dump() for t in req.tasks]
    if not tasks:
        if req.assignment_count:
            for i in range(1, req.assignment_count + 1):
                tasks.append(
                    {
                        "title": f"Assignment {i}",
                        "duration_hours": None,
                        "priority": 3,
                        "deadline_hour": None,
                        "category": "assignment",
                    }
                )
        if req.exam_count:
            for i in range(1, req.exam_count + 1):
                tasks.append(
                    {
                        "title": f"Exam {i}",
                        "duration_hours": None,
                        "priority": 5,
                        "deadline_hour": None,
                        "category": "exam",
                    }
                )
    return tasks


def extract_schedule_inputs(
    text: str,
    gemini_client: GeminiClient | None = None,
) -> dict[str, Any]:
    """Extract schedule tasks and constraints using schema-validated Gemini + rule fallback."""
    extraction_source = "rule_fallback"
    rejection_reason: str | None = None
    parsed_req: ExtractedScheduleRequest | None = None

    if gemini_client is not None and gemini_client.is_configured():
        raw_json = gemini_client.extract_structured_json(text, _SCHEDULE_EXTRACTION_PROMPT)
        if raw_json is not None:
            validated, err = parse_and_validate_model_json(raw_json, ExtractedScheduleRequest)
            if validated is not None:
                parsed_req = validated
                extraction_source = "gemini_validated"
            else:
                extraction_source = "gemini_rejected_fallback"
                rejection_reason = err

    if parsed_req is None:
        parsed_req = _extract_schedule_rule(text)

    tasks = _expand_counts_if_needed(parsed_req)
    for t in tasks:
        if t.get("deadline_hour") is None and isinstance(t.get("deadline"), (int, float)):
            t["deadline_hour"] = float(t["deadline"])

    window_hours = (
        parsed_req.window_hours
        if parsed_req.window_hours is not None
        else parsed_req.available_hours
    )

    # Clarify ONLY if tasks is empty.
    missing_fields = ["tasks"] if not tasks else []

    extracted_json = {
        "start_time": parsed_req.start_time,
        "window_hours": window_hours,
        "sleep_hours": parsed_req.sleep_hours,
        "tasks": [
            {
                "title": t["title"],
                "duration_hours": t["duration_hours"],
                "priority": t["priority"],
                "deadline": t.get("deadline") if t.get("deadline") is not None else t.get("deadline_hour"),
            }
            for t in tasks
        ],
        "missing": missing_fields,
    }

    return {
        "start_time": parsed_req.start_time,
        "window_hours": window_hours,
        "sleep_hours": parsed_req.sleep_hours,
        "available_hours": window_hours,
        "tasks": tasks,
        "assignment_count": parsed_req.assignment_count,
        "exam_count": parsed_req.exam_count,
        "optimizer": parsed_req.optimizer,
        "missing_fields": missing_fields,
        "extracted_json": extracted_json,
        "extraction_source": extraction_source,
        "rejection_reason": rejection_reason,
    }


def apply_schedule_followup(
    draft: dict[str, Any],
    followup_text: str,
    gemini_client: GeminiClient | None = None,
) -> dict[str, Any]:
    """Merge a user's follow-up clarification into an existing pending schedule draft."""
    updated = {
        "available_hours": draft.get("available_hours"),
        "tasks": [dict(t) for t in draft.get("tasks", [])],
        "optimizer": draft.get("optimizer", "simulated_annealing"),
    }
    lower = followup_text.strip().lower()
    extraction_source = "rule_fallback"
    rejection_reason: str | None = None

    # Fast path for explicit defaults confirmation.
    if re.search(r"\b(use\s+)?defaults?\b", lower):
        if updated["available_hours"] is None:
            updated["available_hours"] = 5.0
        for task in updated["tasks"]:
            if task.get("duration_hours") is None:
                task["duration_hours"] = 2.0 if task.get("category") == "exam" else 1.0
            if task.get("priority") is None:
                task["priority"] = 5 if task.get("category") == "exam" else 3
        return {
            **updated,
            "missing_fields": [],
            "extraction_source": "rule_defaults",
            "rejection_reason": None,
        }

    # Try Gemini structured merge first when configured.
    if gemini_client is not None and gemini_client.is_configured():
        context_prompt = (
            f"Pending schedule draft: {json.dumps(updated)}\n"
            f"User follow-up: {followup_text}\n"
            "Return the complete updated schedule JSON."
        )
        raw_json = gemini_client.extract_structured_json(
            context_prompt, _SCHEDULE_EXTRACTION_PROMPT
        )
        if raw_json is not None:
            validated, err = parse_and_validate_model_json(raw_json, ExtractedScheduleRequest)
            if validated is not None and validated.tasks:
                tasks = [t.model_dump() for t in validated.tasks]
                avail = (
                    validated.available_hours
                    if validated.available_hours is not None
                    else updated["available_hours"]
                )
                missing = []
                if avail is None:
                    missing.append("available_hours")
                if any(t["duration_hours"] is None for t in tasks):
                    missing.append("task_durations")
                return {
                    "available_hours": avail,
                    "tasks": tasks,
                    "optimizer": validated.optimizer,
                    "missing_fields": missing,
                    "extraction_source": "gemini_validated",
                    "rejection_reason": None,
                }
            extraction_source = "gemini_rejected_fallback"
            rejection_reason = err

    # Deterministic rule merge: category-level details (e.g., "assignments take 1h priority 3, exams take 2h priority 5 due 4h")
    explicit_budget = re.search(
        r"(?:available|budget|tomorrow|today|have)\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)?",
        followup_text,
        re.IGNORECASE,
    )
    if explicit_budget and updated["available_hours"] is None:
        updated["available_hours"] = float(explicit_budget.group(1))

    # Also check inline task specifications if user named specific tasks
    inline_rule = _extract_schedule_rule(followup_text)
    if inline_rule.tasks and all(t.duration_hours is not None for t in inline_rule.tasks):
        updated["tasks"] = [t.model_dump() for t in inline_rule.tasks]
        if inline_rule.available_hours is not None:
            updated["available_hours"] = inline_rule.available_hours
    else:
        cat_matches = list(_CATEGORY_DETAIL_RE.finditer(followup_text))
        for match in cat_matches:
            raw_cat = match.group(1).lower()
            dur = float(match.group(2))
            prio = int(match.group(3)) if match.group(3) else None
            deadline = float(match.group(4)) if match.group(4) else None
            target_cat = (
                "exam"
                if raw_cat.startswith("exam")
                else "assignment"
                if raw_cat.startswith("assign")
                else "general"
            )
            for task in updated["tasks"]:
                if task.get("category") == target_cat or target_cat == "general":
                    task["duration_hours"] = dur
                    if prio is not None:
                        task["priority"] = max(1, min(5, prio))
                    if deadline is not None:
                        task["deadline_hour"] = deadline

        # Fallback: "each 1.5h" or a single bare duration when all tasks still lack durations
        if any(t.get("duration_hours") is None for t in updated["tasks"]):
            each_match = _EACH_DETAIL_RE.search(followup_text)
            if each_match:
                dur = float(each_match.group(1))
                for task in updated["tasks"]:
                    if task.get("duration_hours") is None:
                        task["duration_hours"] = dur

    missing_fields: list[str] = []
    if updated["available_hours"] is None:
        missing_fields.append("available_hours")
    if not updated["tasks"]:
        missing_fields.append("tasks")
    elif any(t.get("duration_hours") is None for t in updated["tasks"]):
        missing_fields.append("task_durations")

    return {
        **updated,
        "missing_fields": missing_fields,
        "extraction_source": extraction_source,
        "rejection_reason": rejection_reason,
    }


def extract_eight_puzzle_board(text: str) -> list[int]:
    """Extract a 9-digit 0..8 permutation from text, or return a default solvable board."""
    digits = [int(d) for d in re.findall(r"\b([0-8])\b", text)]
    if len(digits) == 9 and set(digits) == set(range(9)):
        return digits
    return [1, 2, 3, 4, 0, 6, 7, 5, 8]


def extract_hanoi_disks(text: str) -> int:
    """Extract disk count in 1..12 from text, defaulting to 3."""
    match = re.search(r"\b(\d{1,2})\s*(?:disks?|rings?|plates?)\b", text, re.IGNORECASE)
    if match:
        val = int(match.group(1))
        if 1 <= val <= 12:
            return val
    return 3
