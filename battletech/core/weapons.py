"""Weapon data model and JSON loader.

A :class:`Weapon` captures everything the damage engine needs plus the
construction fields (``tons``, ``slots``, ``bv2``) that a future mech-builder
will use. Weapons are loaded from ``battletech/data/weapons.json`` so the
arsenal can grow without code changes.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

# Location of the bundled, hand-curated weapon database.
DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "weapons.json"

# Short-range bracket damage modifier is never applied here; damage_by_bracket
# keys use these bracket names.
BRACKETS = ("short", "medium", "long")


@dataclass(frozen=True)
class Weapon:
    """A single BattleTech weapon system.

    Range bands ``short``/``medium``/``long`` are the maximum hex distance of
    each bracket. ``min_range`` is the minimum-range value (0 == none).

    Damage is expressed one of three ways:

    * Simple weapons use ``damage`` (points per hit).
    * Cluster weapons set ``cluster_size`` > 0 and ``damage_per_missile``
      (each sub-munition that hits deals that much).
    * Multi-shot ballistics (Ultra/Rotary ACs) set ``shots`` > 1 and use
      ``damage`` per shot; the cluster table decides how many shots connect.

    ``damage_by_bracket`` optionally overrides per-hit/per-missile damage by
    range bracket (used for ATMs, whose matched ammo trades damage for reach).
    """

    name: str
    tech_base: str          # "IS" or "Clan"
    category: str           # "energy", "ballistic", or "missile"
    heat: int               # heat per shot
    min_range: int
    short: int
    medium: int
    long: int
    damage: int = 0

    # Construction fields (populated now, used by a future mech-builder).
    tons: float = 0.0
    slots: int = 0
    bv2: float = 0.0

    # Cluster / multi-shot / special behavior.
    cluster_size: int = 0
    damage_per_missile: int = 0
    shots: int = 1                       # max simultaneous shots (Ultra/Rotary)
    cluster_roll_mod: int = 0            # static cluster-roll bonus (e.g. Artemis +2)
    damage_by_bracket: Optional[dict] = None
    special: tuple = ()                  # flags: pulse, streak, lbx, ultra, rotary, hag, ...
    ammo_per_ton: int = 0
    notes: str = ""

    @property
    def is_cluster(self) -> bool:
        return self.cluster_size > 0

    @property
    def is_multishot(self) -> bool:
        return self.shots > 1

    @property
    def effective_heat(self) -> int:
        """Heat actually generated when the weapon is fired fully.

        Multi-shot autocannons generate heat per shot fired.
        """
        return self.heat * self.shots

    def damage_at(self, bracket: str) -> int:
        """Per-hit (or per-missile) damage at a given range bracket."""
        if self.damage_by_bracket:
            return int(self.damage_by_bracket.get(bracket, self.damage))
        return self.damage

    def max_damage(self, bracket: str = "short") -> int:
        """Theoretical maximum damage if everything connects (no to-hit)."""
        dmg = self.damage_at(bracket)
        if self.is_cluster:
            return self.cluster_size * (self.damage_per_missile or dmg)
        if self.is_multishot:
            return self.shots * dmg
        return dmg


def _weapon_from_entry(entry: dict) -> Weapon:
    return Weapon(
        name=entry["name"],
        tech_base=entry.get("tech_base", "IS"),
        category=entry.get("category", "energy"),
        heat=int(entry.get("heat", 0)),
        min_range=int(entry.get("min_range", 0)),
        short=int(entry["short"]),
        medium=int(entry["medium"]),
        long=int(entry["long"]),
        damage=int(entry.get("damage", 0)),
        tons=float(entry.get("tons", 0.0)),
        slots=int(entry.get("slots", 0)),
        bv2=float(entry.get("bv2", 0.0)),
        cluster_size=int(entry.get("cluster_size", 0)),
        damage_per_missile=int(entry.get("damage_per_missile", 0)),
        shots=int(entry.get("shots", 1)),
        cluster_roll_mod=int(entry.get("cluster_roll_mod", 0)),
        damage_by_bracket=entry.get("damage_by_bracket"),
        special=tuple(entry.get("special", [])),
        ammo_per_ton=int(entry.get("ammo_per_ton", 0)),
        notes=entry.get("notes", ""),
    )


def load_weapons(path: Path | str = DATA_PATH) -> dict[str, Weapon]:
    """Load the weapon database, returning a name -> :class:`Weapon` mapping."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    weapons: dict[str, Weapon] = {}
    for entry in data["weapons"]:
        weapon = _weapon_from_entry(entry)
        weapons[weapon.name] = weapon
    return weapons


class WeaponDB:
    """Convenience wrapper with case-insensitive lookup over the database."""

    def __init__(self, weapons: Optional[dict[str, Weapon]] = None):
        self._weapons = weapons if weapons is not None else load_weapons()
        self._lower = {name.lower(): name for name in self._weapons}

    def __contains__(self, name: str) -> bool:
        return name.lower() in self._lower

    def __iter__(self):
        return iter(self._weapons.values())

    def __len__(self) -> int:
        return len(self._weapons)

    def names(self) -> list[str]:
        return sorted(self._weapons)

    def get(self, name: str) -> Weapon:
        key = self._lower.get(name.lower())
        if key is None:
            raise KeyError(f"Unknown weapon: {name!r}")
        return self._weapons[key]

    def filter(self, *, tech_base: str | None = None, category: str | None = None):
        for weapon in self._weapons.values():
            if tech_base and weapon.tech_base.lower() != tech_base.lower():
                continue
            if category and weapon.category.lower() != category.lower():
                continue
            yield weapon
