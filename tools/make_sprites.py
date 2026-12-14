"""Export Spiritbound's original pixel-art PNGs using pygame-ce."""
import argparse
from pathlib import Path
import sys

import pygame
from character_art import DESIGNS, character
from creature_art import CreatureArt, RECIPES
from make_sprite_sheets import export

ROOT = Path(__file__).resolve().parents[1]
SPRITES = ROOT / "assets" / "sprites"
sys.path.insert(0, str(ROOT))
from game.data import SPECIES
from game.routines import ROUTES
from game.living import VISITORS
from game.ui import _slug


def _contact_sheet(creatures, characters):
    pygame.font.init()
    font = pygame.font.Font(None, 20)
    split = (len(creatures)+5)//6 * 152
    sheet = pygame.Surface((864, split + (len(characters)+5)//6 * 114))
    sheet.fill("#1c2339")
    for entries, top_y, cell_h in ((creatures, 0, 152), (characters, split, 114)):
        for i, (label, sprite) in enumerate(entries):
            x, y = (i % 6) * 144, top_y + (i // 6) * cell_h
            pygame.draw.rect(sheet, "#303d59", (x+4, y+4, 136, cell_h-8), border_radius=7)
            dims = (sprite.get_width() * 2, sprite.get_height() * 2)
            preview = pygame.transform.scale(sprite, dims)
            sheet.blit(preview, (x + (144-dims[0])//2, y+5))
            text = font.render(label, True, "#e5e9e8")
            sheet.blit(text, (x + (144-text.get_width())//2, y+cell_h-20))
    return sheet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=SPRITES)
    parser.add_argument("--preview", type=Path, help="write a sprite contact sheet")
    args = parser.parse_args()
    for folder in ("characters", "creatures"):
        (args.output / folder).mkdir(parents=True, exist_ok=True)
    creatures, characters = [], []
    for sid, species in SPECIES.items():
        path = args.output / "creatures" / f"{sid}.png"
        if sid in RECIPES:
            art = CreatureArt()
            RECIPES[sid](art)
            pygame.image.save(art.finish(sid), path)
            creatures.append((species["name"], art.surf))
        elif path.is_file():
            creatures.append((species["name"], pygame.image.load(path)))
    walkers = {'player'} | {_slug(name) for name in ROUTES}
    walkers.update(_slug(n['name']) for group in VISITORS.values() for n in group if n.get('shop'))
    for name, design in DESIGNS.items():
        for facing in ("down", "up", "right"):
            sprite = character(design, facing)
            pygame.image.save(sprite, args.output / "characters" / f"{name}_{facing}.png")
            if name in walkers:
                for pose in (1, 2):
                    step = character(design, facing, pose)
                    pygame.image.save(step, args.output / "characters" / f"{name}_{facing}_{pose}.png")
            if facing == "down":
                characters.append((name.replace("_", " ").title(), sprite))
    if args.preview:
        args.preview.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(_contact_sheet(creatures, characters), args.preview)
    print(f"Exported {len(creatures)} Aethers and {len(characters)} character designs.")
    if args.output.resolve() == SPRITES:
        try:
            export()
        except ValueError as exc:
            parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
