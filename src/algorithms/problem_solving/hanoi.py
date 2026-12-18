"""Recursive Towers of Hanoi solver."""

from __future__ import annotations

from typing import Any


def solve_hanoi(
    n_disks: int,
    source: str = "A",
    auxiliary: str = "B",
    target: str = "C",
) -> dict[str, Any]:
    """Generate the minimum 2^n - 1 move sequence for Towers of Hanoi.

    Inputs:
        n_disks: Number of disks (integer in ``1..12``).
        source: Starting peg name.
        auxiliary: Helper peg name.
        target: Destination peg name.

    Assumptions:
        Standard 3-peg Towers of Hanoi rules: one top disk moved at a time,
        and no larger disk may sit on a smaller disk.

    Complexity:
        Time: Theta(2^n) because the optimal solution itself has 2^n - 1 moves.
        Space: O(n) recursion stack depth plus O(2^n) output move list.

    Limitations:
        Capped at 12 disks (4,095 moves) so UI rendering and memory stay fast.
    """
    if isinstance(n_disks, bool) or not isinstance(n_disks, int) or n_disks < 1 or n_disks > 12:
        raise ValueError(f"n_disks must be an integer in 1..12, got {n_disks!r}")

    pegs = {source.strip(), auxiliary.strip(), target.strip()}
    if len(pegs) != 3 or "" in pegs:
        raise ValueError("source, auxiliary, and target must be 3 distinct non-empty peg names")

    moves: list[dict[str, Any]] = []

    def _recurse(disks: int, src: str, aux: str, dst: str) -> None:
        if disks == 1:
            moves.append({"step": len(moves) + 1, "disk": 1, "from_peg": src, "to_peg": dst})
            return
        _recurse(disks - 1, src, dst, aux)
        moves.append({"step": len(moves) + 1, "disk": disks, "from_peg": src, "to_peg": dst})
        _recurse(disks - 1, aux, src, dst)

    _recurse(n_disks, source, auxiliary, target)
    return {
        "n_disks": n_disks,
        "source": source,
        "auxiliary": auxiliary,
        "target": target,
        "moves": moves,
        "move_count": len(moves),
        "expected_moves": (1 << n_disks) - 1,
    }
