"""Expected damage per round for a single weapon under stated conditions.

This ties the to-hit probability to the per-hit damage model:

* Simple weapon:          E = P(hit) * damage
* Cluster weapon:         E = P(hit) * E[sub-munitions hit] * damage_per_missile
* Streak cluster:         E = P(hit) * (whole salvo)          (no cluster roll)
* Multi-shot AC (U/RAC):  E = P(hit) * E[shots hit] * damage  (cluster table on shots)

HAG cluster rolls shift with range (+2 short / 0 medium / -2 long); ATM-style
weapons can vary per-missile damage by bracket via ``damage_by_bracket``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from . import cluster, tohit

# Cluster-roll shift for Hyper-Assault Gauss by range bracket.
HAG_CLUSTER_MOD = {"short": 2, "medium": 0, "long": -2}


@dataclass
class DamageResult:
    weapon_name: str
    expected_damage: float
    p_hit: float
    target_number: int
    bracket: Optional[str]
    in_range: bool
    heat: int
    expected_on_hit: float = 0.0   # expected damage given the attack connects
    jam_prob: float = 0.0
    breakdown: dict = field(default_factory=dict)


def cluster_roll_mod(weapon, bracket: Optional[str]) -> int:
    """Total cluster-roll modifier for ``weapon`` at ``bracket``."""
    mod = weapon.cluster_roll_mod
    if "hag" in weapon.special and bracket is not None:
        mod += HAG_CLUSTER_MOD.get(bracket, 0)
    return mod


def expected_damage_on_hit(weapon, bracket: Optional[str]) -> float:
    """Expected damage delivered assuming the attack has already hit."""
    dmg = weapon.damage_at(bracket) if bracket else weapon.damage

    # Streak systems: if the attack hits, the entire salvo hits.
    if "streak" in weapon.special and weapon.is_cluster:
        return weapon.cluster_size * (weapon.damage_per_missile or dmg)

    # Cluster missiles / LB-X pellets / MRM / ATM / HAG.
    if weapon.is_cluster:
        mod = cluster_roll_mod(weapon, bracket)
        hits = cluster.expected_hits(weapon.cluster_size, mod)
        return hits * (weapon.damage_per_missile or dmg)

    # Multi-shot autocannons: cluster table decides how many shots land.
    if weapon.is_multishot:
        hits = cluster.expected_hits(weapon.shots, weapon.cluster_roll_mod)
        return hits * dmg

    # Simple direct-fire weapon.
    return dmg


def jam_probability(weapon) -> float:
    """Probability the weapon jams this round (Ultra/Rotary autocannons)."""
    if not weapon.is_multishot:
        return 0.0
    from . import dice
    if "rotary" in weapon.special and weapon.shots >= 5:
        # Firing 5-6 rounds: a natural 2 or 3 jams the weapon.
        return dice.prob_equal(2) + dice.prob_equal(3)
    if "ultra" in weapon.special or "rotary" in weapon.special:
        # A natural 2 jams the weapon.
        return dice.prob_equal(2)
    return 0.0


def expected_damage(weapon, *, gunnery: int, distance: int, **conditions) -> DamageResult:
    """Expected damage for ``weapon`` at ``distance`` given firing conditions.

    Extra keyword conditions are passed through to :func:`tohit.compute_tohit`
    (attacker_move, target_hexes, target_jumped, attacker_heat, woods, extra).
    """
    th = tohit.compute_tohit(weapon, gunnery=gunnery, distance=distance, **conditions)
    heat = weapon.effective_heat

    if not th.in_range or th.p_hit == 0.0:
        return DamageResult(
            weapon_name=weapon.name,
            expected_damage=0.0,
            p_hit=th.p_hit,
            target_number=th.target_number,
            bracket=th.bracket,
            in_range=th.in_range,
            heat=heat,
            breakdown=th.breakdown,
        )

    on_hit = expected_damage_on_hit(weapon, th.bracket)
    return DamageResult(
        weapon_name=weapon.name,
        expected_damage=th.p_hit * on_hit,
        p_hit=th.p_hit,
        target_number=th.target_number,
        bracket=th.bracket,
        in_range=True,
        heat=heat,
        expected_on_hit=on_hit,
        jam_prob=jam_probability(weapon),
        breakdown=th.breakdown,
    )
