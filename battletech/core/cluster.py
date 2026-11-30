"""The Cluster Hits Table and its expected-value computation.

Cluster weapons (LRMs, SRMs, LB-X autocannons, MRMs, ATMs, HAGs, and the
multi-shot Ultra/Rotary autocannons) do not deliver their whole salvo on a
hit. Instead, after the attack hits, the player rolls 2d6 and consults the
Cluster Hits Table to see how many sub-munitions actually connect. The
expected number of hits is therefore the probability-weighted average over
that table -- which is exactly what makes a damage calculator worthwhile.
"""

from __future__ import annotations

from . import dice

# Official BattleTech Cluster Hits Table (Total Warfare / TechManual).
#
# Keyed by cluster size (the table column). Each value lists the number of
# sub-munitions that hit for 2d6 results 2..12 (eleven entries, index 0 == a
# roll of 2). Only the columns that correspond to real weapon salvo sizes are
# present; arbitrary sizes are mapped to the nearest column by ``_column_for``.
CLUSTER_TABLE: dict[int, list[int]] = {
    2:  [1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2],
    3:  [1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 3],
    4:  [1, 2, 2, 2, 3, 3, 3, 4, 4, 4, 4],
    5:  [1, 2, 2, 3, 3, 3, 4, 4, 5, 5, 5],
    6:  [2, 2, 3, 3, 4, 4, 4, 5, 6, 6, 6],
    9:  [3, 3, 4, 4, 5, 5, 6, 7, 8, 9, 9],
    10: [3, 3, 4, 6, 6, 6, 6, 8, 8, 10, 10],
    12: [4, 4, 5, 6, 8, 8, 8, 9, 10, 12, 12],
    15: [5, 5, 6, 9, 9, 9, 10, 12, 12, 15, 15],
    20: [6, 6, 9, 12, 12, 12, 13, 16, 16, 20, 20],
    30: [10, 10, 12, 18, 18, 18, 20, 24, 24, 30, 30],
    40: [12, 12, 18, 24, 24, 24, 26, 32, 32, 40, 40],
}

_COLUMNS = sorted(CLUSTER_TABLE)


def _column_for(size: int) -> int:
    """Return the table column to use for a salvo of ``size`` sub-munitions.

    Real weapons always land on an existing column. For robustness, any other
    size snaps to the nearest available column (ties favor the lower column).
    """
    if size in CLUSTER_TABLE:
        return size
    if size <= _COLUMNS[0]:
        return _COLUMNS[0]
    if size >= _COLUMNS[-1]:
        return _COLUMNS[-1]
    best = min(_COLUMNS, key=lambda c: (abs(c - size), c))
    return best


def hits_for_roll(size: int, roll: int, roll_mod: int = 0) -> int:
    """Number of sub-munitions that hit for a given 2d6 ``roll``.

    ``roll_mod`` shifts the effective roll before the table lookup (for
    example Artemis IV gives +2, a HAG at long range gives -2). The result is
    capped at the actual salvo ``size``.
    """
    col = _column_for(size)
    effective = max(2, min(12, roll + roll_mod))
    hits = CLUSTER_TABLE[col][effective - 2]
    return min(hits, size)


def expected_hits(size: int, roll_mod: int = 0) -> float:
    """Expected number of sub-munitions that hit, given the attack connects.

    This is the probability-weighted average over all 2d6 cluster rolls.
    """
    return sum(
        dice.prob_equal(roll) * hits_for_roll(size, roll, roll_mod)
        for roll in range(2, 13)
    )
