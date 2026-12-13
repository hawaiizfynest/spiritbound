<h1 align="center">
  <img src=".github/images/spiritbound.png" alt="Spiritbound: Legends of Aetheria" width="960">
</h1>

<p align="center">
  <strong><a href="https://github.com/hawaiizfynest/spiritbound/releases/latest">Download for Windows</a></strong> ·
  <a href="#update-history">Update history</a> ·
  <a href="#what-might-come-next">What might come next</a> ·
  <a href="#controls">Controls</a> ·
  <a href="#field-atlas">Field Atlas</a> ·
  <a href="#run-from-source">Run from source</a>
</p>

The Aether Spring has fallen silent. In Vale Village, Mentor Wren has three companions to offer you. Pick one, take the east road into the tall grass, and find out what happened to the Spring’s guardian.

**Spiritbound: Legends of Aetheria** is a single-player, GBA-style RPG with top-down exploration and turn-based battles. Raise a team of six, follow lanterns across the Saltwind coast, and search the snowy reeds of Frostmere after dark. The people you help and the Aethers you set free can change how the first story ends.

<p align="center"><strong>38 Aethers</strong> · 36 to bond with &nbsp; | &nbsp; <strong>14 areas</strong> including interiors &nbsp; | &nbsp; <strong>3 story quests</strong> · 9 side quests</p>

| Vale Village | Saltwind Harbor |
|:---:|:---:|
| ![The player outside the timber-framed village shop](.github/images/vale-storefront.png) | ![The fishing pier with a report of three nearby wild Aethers](.github/images/saltwind-pier.png) |
| **Double battles** | **Field Atlas** |
| ![Cindle and Sprigit facing Rimehare and Noctisk in the snow](.github/images/doubles.png) | ![The gold quest route from Hollow Grove back to Vale Village](.github/images/atlas-route.png) |

## Play on Windows

1. Open the [latest release](https://github.com/hawaiizfynest/spiritbound/releases/latest) and choose **Spiritbound.exe** under **Assets**. No installer, Python, or separate art and audio downloads needed.
2. Put the executable in a folder you can write to, run it, and choose **New Game**. Pick one of three save slots.
3. Find **Mentor Wren** outside the northeast house in Vale Village. Choose a partner, open the atlas with **G** or **Xbox View**, then select **The Hollow Spring** and press **Z** or **Xbox A** to track it.

**Updating?** Use **Pause → Save**, close the game, and back up your saves. Replace only `Spiritbound.exe`. Keep `spiritbound_save.json`, `spiritbound_save_2.json`, and `spiritbound_save_3.json` beside it for whichever slots you use. Choose **Continue** to pick up where you left off.

### Choose your first Aether

| ![Cindle](assets/sprites/creatures/cindle.png) | ![Sprigit](assets/sprites/creatures/sprigit.png) | ![Driblet](assets/sprites/creatures/driblet.png) |
|:---:|:---:|:---:|
| **Cindle · Ember** | **Sprigit · Verdant** | **Driblet · Tide** |
| The fastest starter. Learns **Flame Fang** at level 6. | Poison a foe with **Toxic Spore** and heal with **Bloom**. | Learns **Aqua Jet** at level 6 and boosts defense with **Mist**. |
| Lv. 16 → **Pyrachs** | Lv. 16 → **Floravine** | Lv. 16 → **Tidewyrm** |

You can bond with all three in one journey. Look for the other two on Frostmere Trail during the day.

## Update history

### [v1.2.0](https://github.com/hawaiizfynest/spiritbound/releases/tag/v1.2.0) · Field Atlas and graphics overhaul

**December 13, 2026**

- **Track a mission from the map.** The regional view shows which exit to take. The local view plots a path to your objective, and gold markers guide you as you walk.
- **See where you’ve been.** Each save slot remembers visited areas, individual footsteps, and your tracked mission. Unexplored ground stays dark.
- **Scout wild Aethers.** Area notices preview nearby species. The atlas lists level ranges, day and night encounters, and pier fishing separately.
- **See Aetheria in new detail.** Updated the sprites for all 38 Aethers and 25 human characters, along with scenery, storefronts, battle backgrounds, effects, menus, and title art.

### [v1.1.0](https://github.com/hawaiizfynest/spiritbound/releases/tag/v1.1.0) · Saltwind and Frostmere

**December 13, 2026**

- Added seven areas, including Saltwind Harbor, the Tidevault, Frostmere Trail, and the Starwell. **The Bell Below** and **Light on the Pass** continued the story alongside six new side quests.
- Added eight Aethers: Shoalfin, Palewing, Brineback, Kelpup, Coilume, Bellreign, Rimehare, and Noctisk. Introduced pier fishing, Signal Corner, and encounters that change after dark.
- Gave players control of both partners in double battles. Added attacks that hit every foe, held charms, and Mentor Wren’s Bond Card upgrades.
- Expanded to three save slots with previews, added Bag sorting and catalog filters, and introduced individual sprite sheets for the full cast.

### Launch and first patches

| Release | Date (UTC) | What changed |
|---|---|---|
| [v1.0.3](https://github.com/hawaiizfynest/spiritbound/releases/tag/v1.0.3) | Jun 24, 2026 | Simplified the one-file Windows build by bundling assets directly and removing the separate icon step. |
| [v1.0.2](https://github.com/hawaiizfynest/spiritbound/releases/tag/v1.0.2) | Jun 23, 2026 | Switched the Windows release build to the PyInstaller spec to include all 11 music and sound files in the executable. |
| [v1.0.1](https://github.com/hawaiizfynest/spiritbound/releases/tag/v1.0.1) | Jun 23, 2026 | Redesigned the spirit-wisp icon and added automated gameplay tests on pushes and pull requests. |
| [v1.0.0](https://github.com/hawaiizfynest/spiritbound/releases/tag/v1.0.0) | Jun 23, 2026 | Launched **The Hollow Spring** with 30 Aethers, three side quests, elemental battles, evolution, the iDentifi catalog, and branching endings. |

## What might come next

These are ideas to explore, not scheduled releases.

- **A new trail beyond Frostmere.** What if the Starwell beacon revealed a hidden valley with its own Aethers, evolutions, and a new guardian?
- **Return trips to Saltwind.** Try a pier fishing tournament or challenge familiar trainers to rematches with new teams.
- **More ways to build a team.** Experiment with dual elements, new charms, or moves that let one partner set up the other in double battles.
- **A better field journal.** Mark new iDentifi entries and show a short notification when a quest advances.

[Suggest an idea or report a bug](https://github.com/hawaiizfynest/spiritbound/issues/new). For bugs, include your game version, area, current quest, and the steps that led to the problem.

## Controls

| Action | Keyboard | Xbox controller |
|---|---|---|
| Move or navigate | Arrows or WASD | D-pad or left stick |
| Confirm, interact, or advance text | Z, Enter, or Space | A |
| Cancel or go back | X, Backspace, or Esc | B |
| Open the menu | C or Tab | Y |
| Open or close the Field Atlas | G | View |
| Pause or manage a charm in Party | P | Start |
| Run or open the release prompt in Party | Shift | X |
| Toggle fullscreen / mute | F11 / M | — |

## Field Atlas

Press **G / View**, select **Pause → Field Atlas**, or confirm an active entry in **Quests**. The game pauses while you read the map.

| Action | Input | What to look for |
|---|---|---|
| Pick a mission | Up / Down | Mint **+** for an offer, gold **!** for an active quest, gold diamond for your destination. |
| Track or untrack | Confirm | Gold markers on the ground. To accept an offer, talk to the quest giver. |
| Switch regional and local views | C / Tab / Xbox Y | White dots are your footsteps. Dark ground is unexplored. White doors are exits, red doors are sealed. |
| Browse areas | Left / Right | Solid markers mean visited, hollow markers mean unvisited. Browsing won’t uncover terrain. |
| Page through wildlife | Shift / Xbox X | Mint names mean already bonded. Saltwind’s last page lists fishing encounters. Previews don’t count as iDentifi sightings. |

**Returning from an older version?** The atlas can infer some past visits from your saved progress, but older saves never recorded footsteps. Walk through those areas again to reveal the terrain. Use **Pause → Save** to keep your new trail.

## Explore and battle

<details>
<summary><strong>Bonding, team building, and elemental matchups</strong></summary>

- Lower a wild Aether’s HP before playing a **Bond Card**. Status effects improve your odds. Bring **one Bond Card and one Sigil Shard** to Mentor Wren for a **Prime Card**.
- Follow either cycle for double damage: **Ember → Verdant → Tide → Ember** or **Bolt → Gale → Terra → Bolt**. Reverse the direction for half damage.
- In doubles, pick a move and target for each partner. **Breakers** and **Fault Line** hit every foe. Using an item, swapping, or trying to flee takes the team’s turn.
- In **Party**, confirm two members to swap positions. Press **C / Tab / Y** to reorder moves. Buy Keen, Bond, or Moss charms from Mira at the Harbor Chandlery and equip one per Aether.
- In the **Bag**, press **C / Tab / Y** to pick up a stack, then confirm its new position. Battle items follow the same order.
- In **iDentifi**, filter by status with Left / Right or by element with **C / Tab / Y**. Show Scholar Aldo all 36 bondable species for a reward. The two guardians don’t count toward that total.

</details>

<details>
<summary><strong>Where to go after Vale Village</strong> (story hints)</summary>

- Head east to Whisper Route. The northern path leads to Hollow Grove and the Spring. The eastern path leads to **Saltwind Harbor**.
- Borrow Tavi’s line, face the ripples at the end of the pier, and press Confirm to cast. Press it again when the float dips. At **Signal Corner**, pay 60 coin and repeat five directions to win a Prime Card.
- After restoring the Spring, speak to Keeper Fen for **The Bell Below**. Once Bellreign is calm, take the northwest trail in Hollow Grove to **Frostmere**.
- Rest at the lodge to choose day or night. Look for Noctisk after dark. Earn the **Frost Badge** from Warden Isel to enter **the Starwell**.
- Open the **Starwell Map** from the Bag. Push the carved stone onto the plate, find the small key, and face the Sentinel.

</details>

## Run from source

Use **Python 3.10+** and **pygame-ce** on Windows, macOS, or Linux. From the repository root:

```sh
python -m pip install -r requirements.txt
python main.py
```

### Build and verify

[CI results](https://github.com/hawaiizfynest/spiritbound/actions/workflows/ci.yml) · [Windows builds](https://github.com/hawaiizfynest/spiritbound/actions/workflows/release.yml) · [All releases](https://github.com/hawaiizfynest/spiritbound/releases)

Run the gameplay tests and check the generated art:

```sh
python tests/test_logic.py
python tools/make_sprite_sheets.py --check
```

<details>
<summary><strong>Build the Windows executable</strong></summary>

On Windows, use [Spiritbound.spec](Spiritbound.spec) so PyInstaller bundles the full `assets/` folder. The smoke test starts a temporary copy of `dist/Spiritbound.exe` and checks the audio files without using your save slots.

```sh
python -m pip install pyinstaller==6.19.0
python build_icon.py
python -m PyInstaller --noconfirm Spiritbound.spec
python tools/smoke_exe.py dist/Spiritbound.exe
```

</details>

<details>
<summary><strong>Browse and regenerate the pixel art</strong></summary>

[Aether roster](sprite-sheets/creatures.png) · [Character roster](sprite-sheets/characters.png) · [Frame metadata](sprite-sheets/frames.json)

- After editing PNGs in `assets/sprites/`, run `python tools/make_sprite_sheets.py`. Commit the individual sheets, both atlases, and frame metadata alongside the art.
- To regenerate the runtime PNGs **from the art recipes**, run `python tools/make_sprites.py --preview build/roster.png`. This replaces manual PNG edits.
- `python tools/benchmark_render.py --screenshots build/previews` captures gameplay scenes and reports draw times. The README uses selected images in `.github/images/` so they stay out of the game download.

</details>

<details>
<summary><strong>Publish a release from GitHub Desktop</strong></summary>

1. Choose an unused `vX.Y.Z` in [VERSION](VERSION) and add a dated entry to the update history above.
2. Commit to `main` and click **Push origin**. The [release workflow](.github/workflows/release.yml) tests gameplay, verifies sheets, builds and smoke-tests the executable, then creates the tag and publishes `Spiritbound.exe`.
3. Check [Releases](https://github.com/hawaiizfynest/spiritbound/releases) for the new version and download. Pushing an already-published version leaves the release unchanged, so documentation-only updates need no version bump.

A version tag push can also publish a release. Running the workflow manually creates a test artifact without publishing.

</details>

## License

Do what you like with it. Rename the world, add maps, write new Aethers, rebalance the type chart. The code is yours to extend.

---

Written by LJ "HawaiizFynest" Eblacas
