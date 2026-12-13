Spiritbound - player and NPC sprites
===================================

Characters load a PNG from here automatically, picked in this order:
  1. <npc-name-slug>.png   e.g. "Mentor Wren"  -> mentor_wren.png   (one NPC)
  2. <role>.png            e.g. that NPC's "pal" -> mentor.png        (all of that role)
  3. built-in procedural art (if neither file exists)
The player uses the key `player`. These original sprites can be regenerated
with `python tools/make_sprites.py` from the project root. After editing PNGs
or adding a character, run `python tools/make_sprite_sheets.py` to refresh
that character's sheet and the combined sheet in sprite-sheets/.

Name slug rule: lowercase, non-letters/digits -> "_"  ("Tender Iris" -> tender_iris).

Facing (overworld characters face up / down / left / right)
----------------------------------------------------------
Simplest: one file (e.g. mentor.png) drawn front-facing - it's used for every
direction, auto-flipped for left. For nicer results, add directional files:
  <key>_down.png  <key>_up.png  <key>_left.png  <key>_right.png
  <key>_side.png  (used for BOTH sides; auto-flipped for left)
A missing side falls back to `_side`, the opposite side flipped, or the base PNG.
The player walk cycle uses `<key>_<direction>_1.png` and `_2.png` for the two
strides. Left-facing strides can be mirrored from right-facing files.

Guidelines
----------
- Transparent background (RGBA PNG); feet at the BOTTOM of the image (it stands
  on its shadow). The bundled sprites use a 32x40 canvas.
- Draw side/base art facing RIGHT (the game flips it for left).
- Nearest-neighbour scaling keeps pixel art crisp.

Packaging the EXE
-----------------
Run `python build_icon.py` and `python -m PyInstaller Spiritbound.spec` from
the project root on Windows. The spec bundles all of assets/ into the EXE.

Written by LJ "HawaiizFynest" Eblacas

Role (pal) names in the game - use as <role>.png (tier 2)
---------------------------------------------------------
elder fisher hiker kid mentor nurse ranger rival scholar shop villager
(plus player.png for the player)
