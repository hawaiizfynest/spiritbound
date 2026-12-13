Spiritbound - creature sprites
=============================

Put a PNG here named exactly <species_id>.png and the game loads it
automatically in place of the built-in procedural art. No code changes needed.
If a file is missing, that creature falls back to the procedural sprite.
The original 64x64 PNGs ship with the game and can be regenerated with
`python tools/make_sprites.py` from the project root. After editing PNGs or
adding a creature, run `python tools/make_sprite_sheets.py` to refresh its
facing sheet and the combined sheet in sprite-sheets/.

Guidelines
----------
- Transparent background (RGBA PNG).
- Draw the creature FACING RIGHT; the game flips it for left-facing automatically.
- Square-ish canvas works best (e.g. 48x48 or 64x64). The image is scaled to fit
  and centred, with nearest-neighbour scaling so pixel art stays crisp.
- Keep it readable small - the same sprite is used in the party list, battle,
  and the iDentifi screen at various sizes.

Packaging the EXE
-----------------
Run `python build_icon.py` and `python -m PyInstaller Spiritbound.spec` from
the project root on Windows. The spec bundles all of assets/ into the EXE.

Written by LJ "HawaiizFynest" Eblacas

Species ids (file name = id + ".png")
-------------------------------------
cindle  sprigit  driblet  pyrachs  floravine  tidewyrm  magmaw  thornkin
coralisk  sparrk  voltagon  zephlit  galecrest  plumage  pebblit  boulderon
tunneler  finnow  marlance  mawbug  mantiscar  cinderbat  duneworm  glimmer
puffcap  craghorn  saltoad  breezel  voltkit  shoalfin  palewing  brineback
kelpup  coilume  bellreign  nullith  rimehare  noctisk
