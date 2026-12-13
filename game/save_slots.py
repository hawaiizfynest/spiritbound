"""Save slot names and validation. Written by LJ "HawaiizFynest" Eblacas."""

import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from .data import MOVES, SPECIES
from .entities import GameData

INVALID = (ValueError, TypeError, KeyError, AttributeError, IndexError, OverflowError, AssertionError)

SLOTS = (1, 2, 3)


def slot_path(first_path, number):
    if number not in SLOTS:
        raise ValueError(f"Unknown save slot: {number}")
    first = Path(first_path)
    if number == 1:
        return first
    return first.with_name(f"{first.stem}_{number}{first.suffix}")


def backup_path(path):
    return Path(str(path) + '.bak')


def backup_slot(path):
    """Never rotate a broken primary over a working recovery copy."""
    try:
        load_slot(path)
    except INVALID:
        return
    # Read/write errors must abort the save rather than lose the previous file.
    tmp = None
    try:
        with NamedTemporaryFile(dir=Path(path).parent, prefix='spiritbound-save-',
                                suffix='.tmp', delete=False) as f:
            tmp = Path(f.name)
            f.write(Path(path).read_bytes())
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, backup_path(path))
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def preview_slot(path):
    errors = INVALID + (OSError,)
    for candidate in (Path(path), backup_path(path)):
        try:
            return load_slot(candidate), candidate != Path(path)
        except errors:
            continue
    return None, False


def load_slot(path):
    save = GameData.load_from_file(path)
    from .maps import MAP_DEFS
    rows = MAP_DEFS.get(save.map_id, {}).get("grid", ())
    if (not rows or not math.isfinite(save.playtime) or not math.isfinite(save.world_clock)
            or not 0 <= save.py < len(rows)
            or not 0 <= save.px < len(rows[save.py])
            or save.facing not in ("up", "down", "left", "right")
            or len(save.party.members) > save.party.MAX_ACTIVE
            or any(a.species_id not in SPECIES or any(m not in MOVES for m in a.moves)
                   for a in save.party.members + save.party.reserve)
            or (save.started and not save.party.members)):
        raise ValueError("Invalid save position or party")
    return save
