import pytest

from battletech.core import loadout as lo
from battletech.core.loadout import FiringOption, Loadout
from battletech.core.weapons import WeaponDB


def opt(name, dmg, heat):
    return FiringOption(name, dmg, heat, result=None)


def test_dissipation_and_budget():
    single = Loadout(name="s", heat_sinks=13, heat_sink_type="single", movement_heat=1)
    assert single.dissipation() == 13
    assert single.heat_dissipation() == 12

    double = Loadout(name="d", heat_sinks=10, heat_sink_type="double", movement_heat=2)
    assert double.dissipation() == 20
    assert double.heat_dissipation() == 18


def test_knapsack_prefers_high_value_within_budget():
    options = [opt("A", 10.0, 6), opt("B", 5.0, 3), opt("C", 4.0, 3), opt("Z", 2.0, 0)]
    chosen = set(lo._knapsack(options, budget=6))
    # Zero-heat Z is always taken; A (10) beats B+C (9) at a budget of 6.
    assert chosen == {0, 3}


def test_knapsack_takes_combo_when_it_wins():
    options = [opt("A", 8.0, 6), opt("B", 5.0, 3), opt("C", 4.0, 3)]
    chosen = set(lo._knapsack(options, budget=6))
    # B + C (9) now beats A (8).
    assert chosen == {1, 2}


def test_knapsack_zero_budget_only_free_weapons():
    options = [opt("A", 10.0, 6), opt("Z", 2.0, 0)]
    assert set(lo._knapsack(options, budget=0)) == {1}


def test_heat_effects_thresholds():
    clean = lo.heat_effects(0)
    assert clean["movement_penalty"] == 0
    assert clean["to_hit_penalty"] == 0
    assert clean["shutdown_roll"] is None
    assert clean["ammo_explosion_roll"] is None

    hot = lo.heat_effects(15)
    assert hot["movement_penalty"] == -3
    assert hot["to_hit_penalty"] == 2
    assert hot["shutdown_roll"] == 4

    melt = lo.heat_effects(30)
    assert melt["shutdown_roll"] == 99
    assert melt["ammo_explosion_roll"] == 8


def test_analyze_alpha_fires_everything():
    db = WeaponDB()
    loadout = Loadout(name="t", weapons=["Medium Laser", "Medium Laser", "PPC"],
                      heat_sinks=10, heat_sink_type="single", movement_heat=0)
    res = lo.analyze_loadout(loadout, db, gunnery=4, distance=3, mode="alpha")
    assert len(res.fired) == 3
    assert res.skipped == []
    assert res.heat_generated == 3 + 3 + 10
    assert res.net_heat == 16 - 10


def test_analyze_sustainable_respects_budget():
    db = WeaponDB()
    loadout = Loadout(name="t", weapons=["Medium Laser", "Medium Laser", "PPC"],
                      heat_sinks=10, heat_sink_type="single", movement_heat=0)
    res = lo.analyze_loadout(loadout, db, gunnery=4, distance=3, mode="sustainable")
    assert res.heat_generated <= loadout.heat_dissipation()
    assert res.net_heat <= 0
