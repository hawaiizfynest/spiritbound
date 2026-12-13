# Spiritbound: Legends of Aetheria

[![CI](https://github.com/HawaiizFynest/spiritbound/actions/workflows/ci.yml/badge.svg)](https://github.com/HawaiizFynest/spiritbound/actions/workflows/ci.yml)
[![Build and Release](https://github.com/HawaiizFynest/spiritbound/actions/workflows/release.yml/badge.svg)](https://github.com/HawaiizFynest/spiritbound/actions/workflows/release.yml)
[![Latest release](https://img.shields.io/github/v/release/HawaiizFynest/spiritbound?sort=semver)](https://github.com/HawaiizFynest/spiritbound/releases/latest)

Explore Aetheria, bond with its wild creatures, and follow the trail from Vale Village to the Hollow Spring, Saltwind Harbor, and the snowy Frostmere pass. Spiritbound combines GBA-style top-down exploration, creature collecting, and turn-based battles built around MP and elemental matchups. All 38 Aethers and the human cast have original pixel art.

Written by LJ "HawaiizFynest" Eblacas

## Play on Windows

Download `Spiritbound.exe` from [Releases](https://github.com/HawaiizFynest/spiritbound/releases/latest). Put it in a writable folder and run it. The standalone build includes its art, music, and sound effects.

The title screen offers three save slots. Slot 1 uses `spiritbound_save.json`, including saves from earlier versions. Slots 2 and 3 use `spiritbound_save_2.json` and `spiritbound_save_3.json`. Keep those files next to the executable when upgrading. Use **Pause → Save** to record progress and per-slot settings. Starting over in an occupied slot requires confirmation.

## Controls

| Action | Keyboard | Xbox controller |
|---|---|---|
| Move or navigate menus | Arrows or WASD | D-pad or left stick |
| Confirm, interact, or advance text | Z, Enter, or Space | A |
| Cancel or go back | X, Backspace, or Esc | B |
| Open the menu | C or Tab | Y |
| Open or close the Field Atlas while exploring | G | View |
| Pause or manage the highlighted Aether's charm | P | Start |
| Run while exploring or open the release prompt in Party | Shift | X |
| Toggle fullscreen | F11 | |
| Toggle mute | M | |

## Field Atlas

Open **G / View** or **Pause → Field Atlas**. You can also confirm an active entry in **Quests** to see its trail. The world pauses while you read the atlas.

- **Up / Down** selects a mission. A mint **+** marks an offer, **!** marks an active objective, and a gold diamond marks your selection. **Z / A** starts or stops tracking. Tracking an offer guides you to the giver; it does not accept the quest for you.
- **C / Y** switches between the regional map and the local trail. Follow the gold route to the next exit or objective. Tracking also puts gold footsteps in the overworld. Face a marked person, chest or switch and interact as usual.
- **Left / Right** browses the 14 areas. Solid markers mean visited; hollow markers mean unvisited. On the local map, dark terrain is unexplored, white dots are your actual footsteps, and red doors are sealed. Browsing a map does not uncover it.
- Entering a wild area briefly shows three common Aethers without interrupting play. In the atlas, **Shift / Xbox X** pages through the area's current walking encounters and level ranges. Mint names are already bonded. Frostmere updates at dawn and dusk. Saltwind's last page lists pier fishing separately. Previews never add entries to iDentifi.

Use **Pause → Save** to keep your trail and tracked mission in that slot. Older saves have no footstep history: the atlas reconstructs visits where your location, quest progress or other recorded actions prove them. Revisit those areas to fill in the terrain.

## Explore and battle

- Weaken wild Aethers before using a Bond Card. Status effects can improve your odds. Bring a Bond Card and a Sigil Shard to Mentor Wren to refine a Prime Card.
- In a double battle, choose a move and target for each of your two active Aethers. Foes can single out a vulnerable partner. Breakers and Fault Line hit every opposing Aether on the field. Using an item, swapping, or trying to flee takes the team's turn.
- Reorder your lead in Party with Confirm. In the Bag, press C / Tab / Y to pick up a stack, then Confirm to place it. Battle item lists follow your Bag's order.
- Buy Keen, Bond, and Moss charms at Mira's Chandlery. Equip one charm per Aether through Party. The iDentifi records seen, bonded, and evolved species. Use Left / Right to filter by status or C / Tab / Y to filter by element. Show Aldo a complete catalog for a reward.
- Enter Saltwind from the east end of Whisper Route. Borrow a line from Tavi and reel in when the float dips. Signal Corner at the harbor charges 60 coin to play for a Prime Card.
- After restoring the Spring, talk to Keeper Fen for **The Bell Below**. When Bellreign is calm, the northwest trail in Hollow Grove opens to **Frostmere**. Find Rimehare among the daytime reeds and look for Noctisk after dark. The lodge lets you rest until day or night.
- Earn the **Frost Badge** from Warden Isel to enter **the Starwell**. Use the dungeon map from the Bag. Push the carved stone onto the plate, find the small key, and face the Sentinel.

## Run from source

Use Python 3.10 or later with pygame-ce. The source runs on Windows, macOS, and Linux. The packaged release targets Windows.

```sh
python -m pip install -r requirements.txt
python main.py
```

## Build and verify

```sh
python tests/test_logic.py
python tools/make_sprite_sheets.py --check
python -m pip install pyinstaller==6.19.0
python build_icon.py
python -m PyInstaller --noconfirm Spiritbound.spec
python tools/smoke_exe.py dist/Spiritbound.exe
```

Build the Windows executable on Windows. The spec bundles `assets/` into a single executable at `dist/Spiritbound.exe`. The smoke test runs the packaged game in a temporary directory and verifies startup and bundled audio.

Update `assets/sprites/` and run `python tools/make_sprite_sheets.py` when adding Aethers or characters. Commit the regenerated individual sheets, atlases, and frame metadata in `sprite-sheets/` together with the art. Use `python tools/make_sprites.py --preview build/roster.png` to regenerate the PNGs from their original art recipes. `python tools/benchmark_render.py --screenshots build/previews` captures scenes and reports local draw times.

## Publish a release from GitHub Desktop

Set `VERSION` to an unused **vX.Y.Z** before publishing a new release. Commit the changes to `main` and click **Push origin** in GitHub Desktop. GitHub Actions checks the version, runs the test suite, checks the sprite sheets, builds and smoke-tests the Windows executable, and publishes it to Releases. The workflow creates the tag on the pushed commit. Once a version has been published, subsequent pushes leave that release alone. Change `VERSION` to publish a later release. The workflow also accepts version tag pushes and can build a downloadable test artifact from the Actions tab.

## License

Do what you like with it. Rename the world, add maps, write new Aethers, rebalance the type chart. The code is yours to extend.
