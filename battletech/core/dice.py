"""2d6 probability helpers.

Every to-hit check in BattleTech is resolved on 2d6, so the whole engine
is built on the distribution of a two-six-sided-dice roll.
"""

from __future__ import annotations

# Number of distinct (die A, die B) combinations that produce each total.
_WAYS = {2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 6, 8: 5, 9: 4, 10: 3, 11: 2, 12: 1}
_TOTAL = 36  # 6 * 6 equally likely combinations


def ways(total: int) -> int:
    """Number of 2d6 combinations that sum to ``total``."""
    return _WAYS.get(total, 0)


def prob_equal(total: int) -> float:
    """Probability that 2d6 equals exactly ``total``."""
    return ways(total) / _TOTAL


def prob_at_least(target: int) -> float:
    """Probability that a 2d6 roll is >= ``target`` (the to-hit test).

    A target number of 2 or less always succeeds; 13 or more is impossible.
    """
    if target <= 2:
        return 1.0
    if target > 12:
        return 0.0
    return sum(w for total, w in _WAYS.items() if total >= target) / _TOTAL


def prob_at_most(target: int) -> float:
    """Probability that a 2d6 roll is <= ``target``."""
    if target < 2:
        return 0.0
    if target >= 12:
        return 1.0
    return sum(w for total, w in _WAYS.items() if total <= target) / _TOTAL
