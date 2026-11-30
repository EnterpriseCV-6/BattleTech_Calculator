"""Entry point for the BattleTech damage calculator CLI.

Run ``python main.py --help`` to see available commands, for example::

    python main.py weapons list
    python main.py weapon damage "Medium Laser" --gunnery 4 --range 4
    python main.py compare "PPC" "Large Laser" "AC/5" --gunnery 4 --range-sweep
    python main.py loadout compare battletech/data/loadouts/hunchback_4g.json \
        --gunnery 4 --range 3 --mode alpha
"""

from battletech.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
