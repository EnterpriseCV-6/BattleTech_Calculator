import pytest

from battletech.core import dice


def test_prob_equal_distribution_sums_to_one():
    total = sum(dice.prob_equal(n) for n in range(2, 13))
    assert total == pytest.approx(1.0)


def test_prob_equal_seven_is_most_likely():
    assert dice.prob_equal(7) == pytest.approx(6 / 36)
    assert dice.prob_equal(2) == pytest.approx(1 / 36)
    assert dice.prob_equal(12) == pytest.approx(1 / 36)


def test_prob_at_least_known_targets():
    assert dice.prob_at_least(7) == pytest.approx(21 / 36)
    assert dice.prob_at_least(8) == pytest.approx(15 / 36)
    assert dice.prob_at_least(10) == pytest.approx(6 / 36)
    assert dice.prob_at_least(12) == pytest.approx(1 / 36)


def test_prob_at_least_edges():
    assert dice.prob_at_least(2) == 1.0
    assert dice.prob_at_least(1) == 1.0
    assert dice.prob_at_least(13) == 0.0


def test_prob_at_most_is_complement():
    for n in range(2, 13):
        assert dice.prob_at_most(n) + dice.prob_at_least(n + 1) == pytest.approx(1.0)
