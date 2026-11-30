import pytest

from battletech.core import tohit
from battletech.core.weapons import Weapon


def make_weapon(**kw):
    base = dict(name="Test", tech_base="IS", category="energy", heat=3,
                min_range=0, short=3, medium=6, long=9, damage=5)
    base.update(kw)
    return Weapon(**base)


def test_target_movement_modifier_table():
    assert tohit.target_movement_modifier(0) == 0
    assert tohit.target_movement_modifier(2) == 1
    assert tohit.target_movement_modifier(4) == 2
    assert tohit.target_movement_modifier(6) == 3
    assert tohit.target_movement_modifier(9) == 4
    assert tohit.target_movement_modifier(17) == 5
    assert tohit.target_movement_modifier(24) == 6
    assert tohit.target_movement_modifier(30) == 7


def test_target_jumped_adds_one():
    assert tohit.target_movement_modifier(3, jumped=True) == 3  # 2 + 1


def test_attacker_heat_modifier_thresholds():
    assert tohit.attacker_heat_modifier(7) == 0
    assert tohit.attacker_heat_modifier(8) == 1
    assert tohit.attacker_heat_modifier(13) == 2
    assert tohit.attacker_heat_modifier(17) == 3
    assert tohit.attacker_heat_modifier(24) == 4


def test_range_bracket_and_modifier():
    w = make_weapon(short=3, medium=6, long=9)
    assert tohit.range_modifier(w, 3) == (0, "short")
    assert tohit.range_modifier(w, 6) == (2, "medium")
    assert tohit.range_modifier(w, 9) == (4, "long")
    assert tohit.range_modifier(w, 10) == (None, None)


def test_minimum_range_penalty():
    w = make_weapon(min_range=6, short=7, medium=14, long=21)
    # At the minimum range value the penalty is +1, growing as range shrinks.
    assert tohit.range_modifier(w, 6) == (1, "short")
    assert tohit.range_modifier(w, 1) == (6, "short")
    # Beyond the minimum there is no penalty.
    assert tohit.range_modifier(w, 7) == (0, "short")


def test_gator_target_number_assembly():
    w = make_weapon()
    th = tohit.compute_tohit(w, gunnery=4, distance=6, attacker_move="run",
                             target_hexes=5, attacker_heat=8, woods="light", extra=1)
    # 4 (gun) + 2 (run) + 3 (target 5 hexes) + [1 heat + 1 woods + 1 extra] + 2 (medium)
    assert th.breakdown["range"] == 2
    assert th.breakdown["other"] == 3
    assert th.target_number == 4 + 2 + 3 + 3 + 2


def test_pulse_bonus():
    w = make_weapon(special=("pulse",))
    th = tohit.compute_tohit(w, gunnery=4, distance=3)
    assert th.target_number == 2  # 4 + range 0 - 2 pulse


def test_out_of_range_is_zero_probability():
    w = make_weapon()
    th = tohit.compute_tohit(w, gunnery=4, distance=99)
    assert th.in_range is False
    assert th.p_hit == 0.0
