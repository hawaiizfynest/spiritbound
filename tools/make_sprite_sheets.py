"""Pack the shipped RGBA sprite frames into individual sheets and roster atlases."""
import argparse
import json
from pathlib import Path
import sys

import pygame

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from game.data import SPECIES
from game.companion_art import battle_pose, field_pose
from game.maps import MAP_DEFS
from game.ui import _char_png_for, _load_creature_png, _slug

OUTPUT = ROOT / "sprite-sheets"
SOURCE = ROOT / "assets" / "sprites"
DIRECTIONS = ("down", "up", "right", "left")
POSES = ("idle", "step_1", "step_2")


def _creature_sheet(species_id):
    img = _load_creature_png(species_id)
    if img is None or not img.get_bounding_rect().height:
        raise ValueError(f"Missing or empty creature art for {species_id}")
    w, h = img.get_size()
    sheet = pygame.Surface((max(w * 3, 128+w), h + max(96, h)), pygame.SRCALPHA)
    frames = {}
    for i, (name, sprite) in enumerate((('right_idle', img), ('left_idle', pygame.transform.flip(img, True, False)),
                                        ('right_breathe', battle_pose(species_id, 1)))):
        sheet.blit(sprite, (i*w, 0))
        frames[name] = [i*w, 0, w, h]
    for row, pose in enumerate(POSES):
        for col, direction in enumerate(DIRECTIONS):
            x, y = col*32, h+row*32
            sheet.blit(field_pose(species_id, direction, row), (x,y))
            frames[f'field_{direction}_{pose}'] = [x,y,32,32]
    sheet.blit(battle_pose(species_id, 2), (128,h))
    frames['right_strike'] = [128,h,w,h]
    return sheet, frames


def _character_sheet(key):
    images = {}
    for row, _ in enumerate(POSES):
        for col, direction in enumerate(DIRECTIONS):
            idle = _char_png_for(key, direction)
            if idle is None or not idle.get_bounding_rect().height:
                raise ValueError(f"Missing or empty {direction}-facing character art for {key}")
            img = _char_png_for(key, direction, row) if row else idle
            # The game returns the same idle Surface when a stride is absent.
            if row == 0 or img is not idle:
                images[row, col] = img
    w = max(img.get_width() for img in images.values())
    h = max(img.get_height() for img in images.values())
    rows = max(row for row, _ in images) + 1
    sheet = pygame.Surface((w * len(DIRECTIONS), h * rows), pygame.SRCALPHA)
    frames = {}
    for (row, col), img in images.items():
        x, y = col * w, row * h
        sheet.blit(img, (x + (w - img.get_width()) // 2, y + h - img.get_height()))
        frames[f"{DIRECTIONS[col]}_{POSES[row]}"] = [x, y, w, h]
    return sheet, frames


def _matches(path, expected):
    if not path.is_file():
        return False
    if isinstance(expected, str):
        return path.read_text(encoding="utf-8", errors="replace") == expected
    try:
        actual = pygame.image.load(path)
    except pygame.error:
        return False
    return (actual.get_size() == expected.get_size()
            and pygame.image.tobytes(actual, "RGBA") == pygame.image.tobytes(expected, "RGBA"))


def outputs():
    cast = {"player": "Player"}
    for region in MAP_DEFS.values():
        for npc in region.get("npcs", ()):
            if not npc.get("sign") and not npc.get("creature"):
                cast[_slug(npc["name"])] = npc["name"]

    manifest = {"version": 1, "rect_format": ["x", "y", "width", "height"], "atlases": {}}
    groups = (("creatures", {sid: data["name"] for sid, data in SPECIES.items()}, _creature_sheet, 6),
              ("characters", cast, _character_sheet, 6))
    files = {}
    for folder, roster, make_sheet, columns in groups:
        sheets = {key: make_sheet(key) for key in sorted(roster)}
        slot_w = max(sheet.get_width() for sheet, _ in sheets.values())
        # Fit each atlas row to the tallest individual sheet in that row.
        atlas_w = min(columns, len(sheets)) * slot_w
        row_heights = []
        for i, (sheet, _) in enumerate(sheets.values()):
            if i % columns == 0:
                row_heights.append(0)
            row_heights[-1] = max(row_heights[-1], sheet.get_height())
        atlas = pygame.Surface((atlas_w, sum(row_heights)), pygame.SRCALPHA)
        records = {}
        for i, (key, (sheet, frames)) in enumerate(sheets.items()):
            x = (i % columns) * slot_w
            y = sum(row_heights[:i // columns])
            atlas.blit(sheet, (x, y))
            path = f"{folder}/{key}.png"
            files[path] = sheet
            records[key] = {"name": roster[key], "sheet": path, "sheet_frames": frames,
                            "atlas_frames": {frame: [x + fx, y + fy, w, h]
                                             for frame, (fx, fy, w, h) in frames.items()}}
        atlas_path = f"{folder}.png"
        files[atlas_path] = atlas
        manifest["atlases"][folder] = {"image": atlas_path, "sprites": records}
    files["frames.json"] = json.dumps(manifest, indent=2) + "\n"
    return files


def export(output=OUTPUT, check=False):
    output = output.resolve()
    if output.is_relative_to(SOURCE.resolve()):
        raise ValueError("Choose a sheet output folder outside assets/sprites.")
    files = outputs()
    old_sheets = {f.relative_to(output).as_posix()
                  for folder in ("characters", "creatures")
                  for f in (output / folder).glob("*.png")} - files.keys()
    if check:
        stale = {path for path, expected in files.items() if not _matches(output / path, expected)}
        if stale or old_sheets:
            changes = "\n".join(sorted(stale | old_sheets))
            raise ValueError(f"Sprite sheets need an update. Run python tools/make_sprite_sheets.py.\n{changes}")
        print(f"Checked {len(files) - 3} individual sheets, two atlases, and frame metadata.")
        return
    for path, content in files.items():
        dest = output / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        if _matches(dest, content):
            continue
        if isinstance(content, str):
            dest.write_text(content, encoding="utf-8", newline="\n")
        else:
            pygame.image.save(content, dest)
    for path in sorted(old_sheets):
        (output / path).unlink()
    print(f"Exported {len(files) - 3} individual sheets, two atlases, and frame metadata.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check sheets without writing them")
    parser.add_argument("--output", type=Path, default=OUTPUT, help="directory for generated sheets")
    args = parser.parse_args()
    try:
        export(args.output, check=args.check)
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
