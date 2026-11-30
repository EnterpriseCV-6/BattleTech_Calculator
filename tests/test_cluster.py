import pytest

from battletech.core import cluster


def test_expected_hits_match_known_averages():
    # These averages are the well-known BattleTech cluster expectations.
    assert cluster.expected_hits(2) == pytest.approx(51 / 36)    # Ultra AC ~1.417
    assert cluster.expected_hits(5) == pytest.approx(122 / 36)   # LRM5 ~3.389
    assert cluster.expected_hits(6) == pytest.approx(147 / 36)   # SRM6 ~4.083
    assert cluster.expected_hits(10) == pytest.approx(227 / 36)  # LRM10 ~6.306
    assert cluster.expected_hits(20) == pytest.approx(462 / 36)  # LRM20 ~12.833


def test_expected_hits_never_exceeds_size():
    for size in cluster.CLUSTER_TABLE:
        assert cluster.expected_hits(size) <= size
        assert cluster.expected_hits(size, roll_mod=10) == pytest.approx(float(size))


def test_positive_roll_mod_increases_hits():
    base = cluster.expected_hits(20)
    boosted = cluster.expected_hits(20, roll_mod=2)
    assert boosted > base
    # Artemis +2 on size 20 computed by hand: 558/36.
    assert boosted == pytest.approx(558 / 36)


def test_negative_roll_mod_decreases_hits():
    assert cluster.expected_hits(20, roll_mod=-2) < cluster.expected_hits(20)


def test_hits_for_roll_caps_and_clamps():
    # A natural 12 maxes the salvo; mod cannot push beyond the table edge.
    assert cluster.hits_for_roll(6, 12) == 6
    assert cluster.hits_for_roll(6, 12, roll_mod=5) == 6
    # A natural 2 with a big penalty still clamps to the minimum column entry.
    assert cluster.hits_for_roll(20, 2, roll_mod=-10) == 6


def test_column_snapping_for_nonstandard_size():
    # Size 7 is not a real column; it should snap to a neighbor and cap at 7.
    assert cluster.expected_hits(7) <= 7
