import pytest

from battletech.core import cluster, damage
from battletech.core.weapons import Weapon, WeaponDB


def make_weapon(**kw):
    base = dict(name="Test", tech_base="IS", category="energy", heat=3,
                min_range=0, short=3, medium=6, long=9, damage=5)
    base.update(kw)
    return Weapon(**base)


def test_simple_weapon_expected_damage():
    w = make_weapon(damage=5)
    res = damage.expected_damage(w, gunnery=4, distance=3)  # TN 4 -> 33/36
    assert res.p_hit == pytest.approx(33 / 36)
    assert res.expected_on_hit == 5
    assert res.expected_damage == pytest.approx(33 / 36 * 5)


def test_cluster_weapon_expected_damage():
    w = make_weapon(category="missile", damage=0, cluster_size=6,
                    damage_per_missile=2)
    res = damage.expected_damage(w, gunnery=4, distance=3)
    on_hit = cluster.expected_hits(6) * 2
    assert res.expected_on_hit == pytest.approx(on_hit)
    assert res.expected_damage == pytest.approx(33 / 36 * on_hit)


def test_streak_hits_whole_salvo():
    w = make_weapon(category="missile", damage=0, cluster_size=6,
                    damage_per_missile=2, special=("streak",))
    res = damage.expected_damage(w, gunnery=4, distance=3)
    assert res.expected_on_hit == 12  # all 6 missiles * 2
    assert res.expected_damage == pytest.approx(33 / 36 * 12)


def test_multishot_uses_cluster_on_shots():
    w = make_weapon(category="ballistic", damage=5, shots=2, heat=1,
                    special=("ultra",), short=7, medium=14, long=21)
    res = damage.expected_damage(w, gunnery=4, distance=5)
    assert res.expected_on_hit == pytest.approx(cluster.expected_hits(2) * 5)
    assert res.heat == 2  # 1 per shot * 2 shots
    assert res.jam_prob == pytest.approx(1 / 36)


def test_rotary_jam_probability_scales_with_shots():
    w = make_weapon(category="ballistic", damage=5, shots=6, heat=1,
                    special=("rotary",), short=5, medium=10, long=15)
    res = damage.expected_damage(w, gunnery=4, distance=4)
    assert res.jam_prob == pytest.approx(3 / 36)


def test_damage_by_bracket_varies_with_range():
    w = make_weapon(category="missile", damage=0, cluster_size=6,
                    damage_by_bracket={"short": 3, "medium": 2, "long": 1},
                    min_range=0, short=5, medium=10, long=15)
    short = damage.expected_damage(w, gunnery=3, distance=5)
    long = damage.expected_damage(w, gunnery=3, distance=15)
    assert short.expected_on_hit == pytest.approx(cluster.expected_hits(6) * 3)
    assert long.expected_on_hit == pytest.approx(cluster.expected_hits(6) * 1)


def test_hag_cluster_mod_by_range():
    w = make_weapon(category="ballistic", damage=0, cluster_size=20,
                    damage_per_missile=1, special=("hag",),
                    short=8, medium=16, long=24)
    short = damage.expected_damage(w, gunnery=3, distance=8)   # +2 cluster
    long = damage.expected_damage(w, gunnery=3, distance=24)   # -2 cluster
    assert short.expected_on_hit == pytest.approx(cluster.expected_hits(20, 2))
    assert long.expected_on_hit == pytest.approx(cluster.expected_hits(20, -2))
    assert short.expected_on_hit > long.expected_on_hit


def test_out_of_range_zero_damage():
    w = make_weapon()
    res = damage.expected_damage(w, gunnery=4, distance=99)
    assert res.in_range is False
    assert res.expected_damage == 0.0


def test_database_loads_and_known_weapon_math():
    db = WeaponDB()
    assert "Medium Laser" in db
    ml = db.get("medium laser")  # case-insensitive
    res = damage.expected_damage(ml, gunnery=4, distance=4)  # medium, TN 6
    assert res.expected_damage == pytest.approx(26 / 36 * 5)
