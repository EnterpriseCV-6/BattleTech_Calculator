"""Command-line interface for the BattleTech damage calculator.

Subcommands::

    weapons list [--tech IS|Clan] [--category energy|ballistic|missile]
    weapons show NAME
    weapon damage NAME --gunnery G --range R [conditions]
    compare NAME [NAME ...] --gunnery G [--range R | --range-sweep] [conditions]
    loadout show FILE
    loadout compare FILE [FILE ...] --gunnery G --range R [--mode M] [conditions]

Shared firing conditions (where applicable): --attacker-move, --target-hexes,
--target-jumped, --attacker-heat, --woods, --extra.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import damage as damage_mod
from .core import loadout as loadout_mod
from .core.weapons import WeaponDB, load_weapons

try:  # Optional prettier tables.
    from rich.console import Console
    from rich.table import Table as _RichTable

    _CONSOLE = Console()
    _HAVE_RICH = True
except Exception:  # pragma: no cover - rich is optional
    _HAVE_RICH = False


# --- output helpers ---------------------------------------------------------

def print_table(headers, rows, title=None):
    """Render a table with rich if available, else aligned plain text."""
    rows = [[str(c) for c in row] for row in rows]
    if _HAVE_RICH:
        table = _RichTable(title=title, header_style="bold")
        for h in headers:
            table.add_column(str(h))
        for row in rows:
            table.add_row(*row)
        _CONSOLE.print(table)
        return

    if title:
        print(f"\n{title}")
    widths = [len(str(h)) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))
    fmt = "  ".join("{:<%d}" % w for w in widths)
    print(fmt.format(*[str(h) for h in headers]))
    print(fmt.format(*["-" * w for w in widths]))
    for row in rows:
        print(fmt.format(*row))


def _fmt(x: float) -> str:
    return f"{x:.2f}"


def _ranges(weapon) -> str:
    base = f"{weapon.short}/{weapon.medium}/{weapon.long}"
    if weapon.min_range:
        return f"min {weapon.min_range}, {base}"
    return base


def _conditions_from_args(args) -> dict:
    return {
        "attacker_move": getattr(args, "attacker_move", "stationary"),
        "target_hexes": getattr(args, "target_hexes", 0),
        "target_jumped": getattr(args, "target_jumped", False),
        "attacker_heat": getattr(args, "attacker_heat", 0),
        "woods": getattr(args, "woods", None),
        "extra": getattr(args, "extra", 0),
    }


def _add_condition_args(parser):
    parser.add_argument("--attacker-move", default="stationary",
                        choices=["stationary", "walk", "run", "jump"],
                        help="Attacker movement this turn (default: stationary).")
    parser.add_argument("--target-hexes", type=int, default=0,
                        help="Hexes the target moved this turn (default: 0).")
    parser.add_argument("--target-jumped", action="store_true",
                        help="Target jumped this turn (+1 to-hit).")
    parser.add_argument("--attacker-heat", type=int, default=0,
                        help="Attacker's current heat (affects to-hit).")
    parser.add_argument("--woods", choices=["light", "heavy"], default=None,
                        help="Intervening/target woods terrain.")
    parser.add_argument("--extra", type=int, default=0,
                        help="Any additional to-hit modifier (cover, immobile -4, etc.).")


# --- commands ---------------------------------------------------------------

def cmd_weapons_list(args, db: WeaponDB):
    weapons = sorted(db.filter(tech_base=args.tech, category=args.category),
                     key=lambda w: (w.tech_base, w.category, w.name))
    rows = []
    for w in weapons:
        rows.append([
            w.name, w.tech_base, w.category, w.heat,
            w.max_damage("short"), _ranges(w), _fmt(w.tons), w.slots, _fmt(w.bv2),
        ])
    print_table(
        ["Weapon", "Tech", "Category", "Heat", "MaxDmg", "Range", "Tons", "Slots", "BV2"],
        rows, title="Weapons",
    )


def cmd_weapons_show(args, db: WeaponDB):
    w = db.get(args.name)
    print(f"\n{w.name}  [{w.tech_base} {w.category}]")
    print(f"  Heat:       {w.heat}" + (f" per shot x{w.shots} = {w.effective_heat}" if w.is_multishot else ""))
    print(f"  Range:      {_ranges(w)} (hexes)")
    if w.is_cluster:
        dps = w.damage_per_missile or "varies by bracket"
        print(f"  Damage:     cluster of {w.cluster_size}, {dps} per sub-munition")
        if w.damage_by_bracket:
            print(f"              by bracket: {w.damage_by_bracket}")
    elif w.is_multishot:
        print(f"  Damage:     {w.damage} per shot, up to {w.shots} shots")
    else:
        print(f"  Damage:     {w.damage}")
    print(f"  Max damage: {w.max_damage('short')}")
    if w.special:
        print(f"  Special:    {', '.join(w.special)}")
    print(f"  Tons/Slots: {w.tons} / {w.slots}")
    print(f"  BV 2.0:     {w.bv2}")
    if w.ammo_per_ton:
        print(f"  Ammo/ton:   {w.ammo_per_ton}")
    if w.notes:
        print(f"  Notes:      {w.notes}")


def cmd_weapon_damage(args, db: WeaponDB):
    w = db.get(args.name)
    res = damage_mod.expected_damage(w, gunnery=args.gunnery, distance=args.range,
                                     **_conditions_from_args(args))
    print(f"\n{w.name} vs target at {args.range} hexes (gunnery {args.gunnery})")
    if not res.in_range:
        print("  Target is out of range.")
        return
    print(f"  Range bracket:      {res.bracket}")
    print(f"  Target number:      {res.target_number}+  (P(hit) = {res.p_hit:.1%})")
    print(f"  Damage on hit:      {_fmt(res.expected_on_hit)}")
    print(f"  Expected damage:    {_fmt(res.expected_damage)}")
    print(f"  Heat generated:     {res.heat}")
    if res.jam_prob:
        print(f"  Jam probability:    {res.jam_prob:.1%}")
    b = res.breakdown
    print(f"  To-hit breakdown:   gunnery {b['gunnery']} + move {b['attacker_move']} "
          f"+ target {b['target_move']} + other {b['other']} + range {b['range']}")


def cmd_compare(args, db: WeaponDB):
    weapons = [db.get(n) for n in args.names]
    conditions = _conditions_from_args(args)

    if args.range_sweep:
        max_long = max(w.long for w in weapons)
        headers = ["Hex"] + [w.name for w in weapons]
        rows = []
        for dist in range(1, max_long + 1):
            row = [dist]
            for w in weapons:
                res = damage_mod.expected_damage(w, gunnery=args.gunnery,
                                                 distance=dist, **conditions)
                row.append(_fmt(res.expected_damage) if res.in_range else "-")
            rows.append(row)
        print_table(headers, rows,
                    title=f"Expected damage by range (gunnery {args.gunnery})")
        return

    if args.range is None:
        print("error: provide --range R or --range-sweep", file=sys.stderr)
        raise SystemExit(2)

    rows = []
    for w in weapons:
        res = damage_mod.expected_damage(w, gunnery=args.gunnery,
                                         distance=args.range, **conditions)
        rows.append([
            w.name,
            res.bracket or "out",
            f"{res.target_number}+" if res.in_range else "-",
            f"{res.p_hit:.1%}" if res.in_range else "-",
            _fmt(res.expected_damage),
            res.heat,
            _fmt(res.expected_damage / res.heat) if res.heat else "inf",
        ])
    rows.sort(key=lambda r: float(r[4]), reverse=True)
    print_table(
        ["Weapon", "Bracket", "TN", "P(hit)", "ExpDmg", "Heat", "Dmg/Heat"],
        rows, title=f"Comparison at {args.range} hexes (gunnery {args.gunnery})",
    )


def cmd_loadout_show(args, db: WeaponDB):
    lo = loadout_mod.load_loadout(args.file)
    print(f"\n{lo.name}  ({lo.mech})")
    print(f"  Heat sinks:   {lo.heat_sinks} {lo.heat_sink_type} "
          f"-> {lo.dissipation()} dissipation/turn")
    print(f"  Movement heat:{lo.movement_heat}")
    print(f"  Heat budget:  {lo.heat_dissipation()} (for weapons)")
    rows = []
    for name in lo.weapons:
        w = db.get(name)
        rows.append([w.name, w.effective_heat, w.max_damage("short"), _ranges(w)])
    print_table(["Weapon", "Heat", "MaxDmg", "Range"], rows)


def _print_loadout_result(res: loadout_mod.LoadoutResult):
    print(f"\n{res.loadout_name}  [mode: {res.mode}]  at {res.distance} hexes")
    rows = [[o.weapon_name, _fmt(o.expected_damage), o.heat] for o in res.fired]
    print_table(["Fired weapon", "ExpDmg", "Heat"], rows)
    if res.skipped:
        held = ", ".join(o.weapon_name for o in res.skipped)
        print(f"  Held (heat): {held}")
    print(f"  Expected damage/round: {_fmt(res.expected_damage)}")
    print(f"  Heat: {res.heat_generated} generated + {res.movement_heat} move "
          f"- {res.dissipation} sinks = net {res.net_heat:+d}")
    if res.net_heat > 0:
        fx = res.heat_effects
        bits = []
        if fx["movement_penalty"]:
            bits.append(f"movement {fx['movement_penalty']} MP")
        if fx["to_hit_penalty"]:
            bits.append(f"to-hit +{fx['to_hit_penalty']}")
        if fx["shutdown_roll"] == 99:
            bits.append("automatic shutdown")
        elif fx["shutdown_roll"]:
            bits.append(f"shutdown avoid {fx['shutdown_roll']}+")
        if fx["ammo_explosion_roll"]:
            bits.append(f"ammo avoid {fx['ammo_explosion_roll']}+")
        if bits:
            print(f"  Heat penalties (at +{res.net_heat} net): {'; '.join(bits)}")


def cmd_loadout_compare(args, db: WeaponDB):
    conditions = _conditions_from_args(args)
    summary = []
    for file in args.files:
        lo = loadout_mod.load_loadout(file)
        print(args.movement_heat)
        print("--")
        res = loadout_mod.analyze_loadout(lo, db, gunnery=args.gunnery,
                                          distance=args.range, mode=args.mode, heat_tolerance=args.heat_tolerance, movement_heat=args.movement_heat,
                                          **conditions)
        _print_loadout_result(res)
        summary.append([res.loadout_name, _fmt(res.expected_damage),
                        res.heat_generated, f"{res.net_heat:+d}"])
    if len(summary) > 1:
        summary.sort(key=lambda r: float(r[1]), reverse=True)
        print_table(["Loadout", "ExpDmg/round", "Heat", "Net"],
                    summary, title="Summary")


# --- parser -----------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="battletech",
        description="Expected-damage calculator for BattleTech weapons and loadouts.",
    )
    parser.add_argument("--data", default=None,
                        help="Path to an alternate weapons.json database.")
    sub = parser.add_subparsers(dest="command", required=True)

    # weapons list / show
    weapons = sub.add_parser("weapons", help="Browse the weapon database.")
    wsub = weapons.add_subparsers(dest="subcommand", required=True)

    wl = wsub.add_parser("list", help="List weapons.")
    wl.add_argument("--tech", choices=["IS", "Clan"], default=None)
    wl.add_argument("--category", choices=["energy", "ballistic", "missile"], default=None)
    wl.set_defaults(func=cmd_weapons_list)

    ws = wsub.add_parser("show", help="Show one weapon's stats.")
    ws.add_argument("name")
    ws.set_defaults(func=cmd_weapons_show)

    # weapon damage
    weapon = sub.add_parser("weapon", help="Single-weapon analysis.")
    wsub2 = weapon.add_subparsers(dest="subcommand", required=True)
    wd = wsub2.add_parser("damage", help="Expected damage for one weapon.")
    wd.add_argument("name")
    wd.add_argument("--gunnery", type=int, required=True)
    wd.add_argument("--range", type=int, required=True, help="Distance in hexes.")
    _add_condition_args(wd)
    wd.set_defaults(func=cmd_weapon_damage)

    # compare
    cmp_ = sub.add_parser("compare", help="Compare weapons' expected damage.")
    cmp_.add_argument("names", nargs="+")
    cmp_.add_argument("--gunnery", type=int, required=True)
    cmp_.add_argument("--range", type=int, default=None, help="Distance in hexes.")
    cmp_.add_argument("--range-sweep", action="store_true",
                      help="Table of expected damage across all ranges.")
    _add_condition_args(cmp_)
    cmp_.set_defaults(func=cmd_compare)

    # loadout show / compare
    loadout = sub.add_parser("loadout", help="Loadout analysis.")
    lsub = loadout.add_subparsers(dest="subcommand", required=True)

    lshow = lsub.add_parser("show", help="Show a loadout definition.")
    lshow.add_argument("file")
    lshow.set_defaults(func=cmd_loadout_show)

    lcmp = lsub.add_parser("compare", help="Compare loadouts' expected damage/round.")
    lcmp.add_argument("files", nargs="+")
    lcmp.add_argument("--gunnery", type=int, required=True)
    lcmp.add_argument("--range", type=int, required=True, help="Distance in hexes.")
    lcmp.add_argument("--mode", choices=["sustainable", "alpha"], default="sustainable")
    lcmp.add_argument("--heat_tolerance", type=int, required=False, default=0, help="Amount of heat willing to go over budget by. (Default 0)")
    lcmp.add_argument("--movement_heat", type=int, required=False, default=0, help="Amount of heat created by movement. (Default 0)")
    _add_condition_args(lcmp)
    lcmp.set_defaults(func=cmd_loadout_compare)

    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    db = WeaponDB() if args.data is None else WeaponDB(load_weapons(args.data))
    try:
        args.func(args, db)
    except KeyError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print(f"error: file not found: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
