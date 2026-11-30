"""GATOR to-hit resolution.

The 2d6 target number for a weapon attack is the sum of:

* **G**unnery skill of the attacking pilot.
* **A**ttacker movement modifier (stationary/walk/run/jump).
* **T**arget movement modifier (based on hexes moved this turn, +1 if jumped).
* **O**ther modifiers (terrain/woods, attacker heat, pulse bonus, a free-form
  extra such as partial cover or an immobile target).
* **R**ange modifier for the bracket, plus any minimum-range penalty.

If the resulting target number exceeds 12 the shot is impossible.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from . import dice

# Attacker movement -> to-hit modifier.
ATTACKER_MOVE = {
    "stationary": 0, "still": 0, "none": 0, "immobile": 0,
    "walk": 1, "walked": 1,
    "run": 2, "ran": 2,
    "jump": 3, "jumped": 3,
}

# Woods / terrain between attacker and target (per the common cases).
WOODS = {None: 0, "none": 0, "clear": 0, "light": 1, "heavy": 2}

RANGE_MOD = {"short": 0, "medium": 2, "long": 4}


def target_movement_modifier(hexes: int, jumped: bool = False) -> int:
    """To-hit penalty for a target that moved ``hexes`` hexes this turn."""
    if hexes <= 0:
        mod = 0
    elif hexes <= 2:
        mod = 1
    elif hexes <= 4:
        mod = 2
    elif hexes <= 6:
        mod = 3
    elif hexes <= 9:
        mod = 4
    elif hexes <= 17:
        mod = 5
    elif hexes <= 24:
        mod = 6
    else:
        mod = 7
    if jumped:
        mod += 1
    return mod


def attacker_heat_modifier(heat: int) -> int:
    """To-hit penalty from the attacker's own accumulated heat."""
    if heat >= 24:
        return 4
    if heat >= 17:
        return 3
    if heat >= 13:
        return 2
    if heat >= 8:
        return 1
    return 0


def range_bracket(weapon, distance: int) -> Optional[str]:
    """Return 'short'/'medium'/'long', or None if the target is out of range."""
    if distance <= weapon.short:
        return "short"
    if distance <= weapon.medium:
        return "medium"
    if distance <= weapon.long:
        return "long"
    return None


def range_modifier(weapon, distance: int):
    """Return ``(modifier, bracket)`` or ``(None, None)`` if out of range."""
    bracket = range_bracket(weapon, distance)
    if bracket is None:
        return None, None
    mod = RANGE_MOD[bracket]
    if weapon.min_range:
        penalty = weapon.min_range - distance + 1
        if penalty > 0:
            mod += penalty
    return mod, bracket


@dataclass
class ToHit:
    """Result of a to-hit computation."""

    target_number: int
    p_hit: float
    bracket: Optional[str]
    in_range: bool
    breakdown: dict = field(default_factory=dict)


def compute_tohit(
    weapon,
    *,
    gunnery: int,
    distance: int,
    attacker_move: str = "stationary",
    target_hexes: int = 0,
    target_jumped: bool = False,
    attacker_heat: int = 0,
    woods: Optional[str] = None,
    extra: int = 0,
) -> ToHit:
    """Assemble the GATOR target number and convert it to a hit probability."""
    rmod, bracket = range_modifier(weapon, distance)
    if rmod is None:
        return ToHit(target_number=99, p_hit=0.0, bracket=None, in_range=False,
                     breakdown={"out_of_range": True})

    g = gunnery
    a = ATTACKER_MOVE.get(attacker_move.lower(), 0)
    t = target_movement_modifier(target_hexes, target_jumped)

    other = attacker_heat_modifier(attacker_heat) + WOODS.get(woods, 0) + extra
    if "pulse" in weapon.special:
        other -= 2  # pulse lasers grant a -2 to-hit bonus

    target_number = g + a + t + other + rmod
    p_hit = dice.prob_at_least(target_number)

    breakdown = {
        "gunnery": g,
        "attacker_move": a,
        "target_move": t,
        "other": other,
        "range": rmod,
        "bracket": bracket,
    }
    return ToHit(
        target_number=target_number,
        p_hit=p_hit,
        bracket=bracket,
        in_range=True,
        breakdown=breakdown,
    )
