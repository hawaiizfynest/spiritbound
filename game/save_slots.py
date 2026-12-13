"""Save slot names and validation. Written by LJ "HawaiizFynest" Eblacas."""

from pathlib import Path

from .entities import GameData

SLOTS = (1, 2, 3)


def slot_path(first_path, number):
    if number not in SLOTS:
        raise ValueError(f"Unknown save slot: {number}")
    first = Path(first_path)
    if number == 1:
        return first
    return first.with_name(f"{first.stem}_{number}{first.suffix}")


def load_slot(path):
    save = GameData.load_from_file(path)
    from .maps import MAP_DEFS
    rows = MAP_DEFS.get(save.map_id, {}).get("grid", ())
    if (not rows or not 0 <= save.py < len(rows)
            or not 0 <= save.px < len(rows[save.py])
            or save.facing not in ("up", "down", "left", "right")
            or (save.started and not save.party.members)):
        raise ValueError("Invalid save position or party")
    return save
