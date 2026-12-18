"""Classical problem-solving algorithms: 8-puzzle, Towers of Hanoi, Wumpus World."""

from src.algorithms.problem_solving.eight_puzzle import (
    DEFAULT_GOAL_STATE,
    count_inversions,
    is_solvable,
    manhattan_distance,
    normalize_board,
    solve_eight_puzzle,
)
from src.algorithms.problem_solving.hanoi import solve_hanoi
from src.algorithms.problem_solving.validator import (
    validate_eight_puzzle_result,
    validate_hanoi_result,
    validate_wumpus_result,
)
from src.algorithms.problem_solving.wumpus import (
    WumpusAgent,
    WumpusEnvironment,
    run_wumpus_simulation,
)

__all__ = [
    "DEFAULT_GOAL_STATE",
    "count_inversions",
    "is_solvable",
    "manhattan_distance",
    "normalize_board",
    "solve_eight_puzzle",
    "solve_hanoi",
    "WumpusAgent",
    "WumpusEnvironment",
    "run_wumpus_simulation",
    "validate_eight_puzzle_result",
    "validate_hanoi_result",
    "validate_wumpus_result",
]
