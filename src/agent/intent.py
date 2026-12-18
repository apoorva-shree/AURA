"""Rule-based intent classifier for Phase 1–4 capabilities."""

from __future__ import annotations

import re

_BFS_PATTERNS = (
    r"\bbfs\b",
    r"\bbreadth[- ]first\b",
    r"\bfewest hops\b",
    r"\bminimum hops\b",
    r"\bunweighted\b",
)

_DFS_PATTERNS = (
    r"\bdfs\b",
    r"\bdepth[- ]first\b",
)

_IDS_PATTERNS = (
    r"\bids\b",
    r"\biterative[- ]deepening\b",
)

_DSTAR_PATTERNS = (
    r"d\*\s*lite",
    r"\bdstar[-_ ]?lite\b",
    r"\breplan\b",
)

_SCHEDULE_PATTERNS = (
    r"\bschedule\b",
    r"\bplan my\b",
    r"\bmake a plan\b",
    r"\bassignments?\b",
    r"\bexams?\b",
    r"\btask planner\b",
    r"\bhill climbing\b",
    r"\bsimulated annealing\b",
)

_PUZZLE_EIGHT_PATTERNS = (
    r"\b8[- ]?puzzle\b",
    r"\beight[- ]?puzzle\b",
)

_PUZZLE_HANOI_PATTERNS = (
    r"\bhanoi\b",
    r"\btowers? of hanoi\b",
)

_PUZZLE_WUMPUS_PATTERNS = (
    r"\bwumpus\b",
)

_PROB_BN_PATTERNS = (
    r"\bbayesian\b",
    r"\bbayes\b",
    r"\bburglary\b",
    r"\balarm network\b",
)

_PROB_GMM_PATTERNS = (
    r"\bgaussian mixture\b",
    r"\bgmm\b",
    r"\bexpectation[- ]maximization\b",
)

_PROB_HMM_PATTERNS = (
    r"\bhmm\b",
    r"\bhidden markov\b",
    r"\bviterbi\b",
    r"\bforward filtering\b",
)

_MEMORY_PROPOSE_PATTERNS = (
    r"\bremember\s+(?:that\s+)?",
    r"\bsave\s+(?:this\s+)?memor(?:y|ies)\b",
)

_MEMORY_LIST_PATTERNS = (
    r"\b(?:list|show|view)\s+(?:my\s+)?memor(?:y|ies)\b",
    r"\bwhat\s+do\s+you\s+remember\b",
)

_MEMORY_DELETE_PATTERNS = (
    r"\b(?:delete|forget|remove|clear)\s+(?:all\s+)?memor(?:y|ies)\b",
)

_PREFERENCE_PATTERNS = (
    r"\b(?:show|view|my|set)\s+preferences?\b",
)

_SEARCH_KEYWORDS = (
    "a*",
    "astar",
    "a-star",
    "shortest path",
    "find path",
    "find a path",
    "path from",
    "route from",
    "navigate",
    "route",
    "path",
)

_UNBUILT_KEYWORDS = (
    "voice mode",
    "send email",
    "calendar sync",
    "postgres",
)

_HELP_PATTERNS = (
    r"\bhelp\b",
    r"\bwhat can you do\b",
    r"\bcapabilities\b",
    r"^(hi|hello|hey)\b",
)


def classify_intent(text: str) -> str:
    """Classify a user message into a deterministic intent label."""
    normalized = text.strip().lower()
    if not normalized:
        return "unknown"

    if any(re.search(p, normalized) for p in _DSTAR_PATTERNS):
        return "shortest_path_dstar_lite"

    if any(re.search(p, normalized) for p in _IDS_PATTERNS):
        return "shortest_path_ids"

    if any(re.search(p, normalized) for p in _DFS_PATTERNS):
        return "shortest_path_dfs"

    if any(re.search(p, normalized) for p in _BFS_PATTERNS):
        return "shortest_path_bfs"

    if any(kw in normalized for kw in _SEARCH_KEYWORDS) or re.search(
        r"\bfrom\s+[a-z0-9_]+\s+to\s+[a-z0-9_]+\b", normalized
    ):
        return "shortest_path_astar"

    if any(re.search(p, normalized) for p in _PUZZLE_EIGHT_PATTERNS):
        return "puzzle_eight"

    if any(re.search(p, normalized) for p in _PUZZLE_HANOI_PATTERNS):
        return "puzzle_hanoi"

    if any(re.search(p, normalized) for p in _PUZZLE_WUMPUS_PATTERNS):
        return "puzzle_wumpus"

    if any(re.search(p, normalized) for p in _PROB_BN_PATTERNS):
        return "prob_bn"

    if any(re.search(p, normalized) for p in _PROB_GMM_PATTERNS):
        return "prob_gmm"

    if any(re.search(p, normalized) for p in _PROB_HMM_PATTERNS):
        return "prob_hmm"

    if any(re.search(p, normalized) for p in _MEMORY_DELETE_PATTERNS):
        return "memory_delete"

    if any(re.search(p, normalized) for p in _MEMORY_LIST_PATTERNS):
        return "memory_list"

    if any(re.search(p, normalized) for p in _MEMORY_PROPOSE_PATTERNS):
        return "memory_propose"

    if any(re.search(p, normalized) for p in _PREFERENCE_PATTERNS):
        return "preference_view"

    if any(re.search(p, normalized) for p in _SCHEDULE_PATTERNS):
        return "task_schedule"

    if any(kw in normalized for kw in _UNBUILT_KEYWORDS):
        return "unbuilt_feature"

    if any(re.search(pattern, normalized) for pattern in _HELP_PATTERNS):
        return "help"

    return "unknown"
