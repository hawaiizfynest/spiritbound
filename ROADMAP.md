# Spiritbound development plan

**Current milestone: v2.0.0 — Echoes Beyond the Spring, local release candidate**

The v2.0.0 candidate includes the wayfinding and guardian balance changes from the completed feedback playtest. The release workflow runs when LJ pushes to `main` through GitHub Desktop.

## v2.0.0 delivered content

- Hushwater Mill, Verdant Hollow and Rootsong Sanctuary.
- Stonebreak access from the existing Ranger Sela progression.
- Bond Thread companion positioning, visible thread alignment and two bell puzzles.
- Permanent mill bridge, mill wheel, root bridge and guardian changes.
- Tidewalk over designated sanctuary water with save and reload support.
- Keeper Aria's settlement quest, Miller Toma's reopened trail and the Rootsong Guardian.
- Visible Reedpip discovery at the mill with a one-time bonded state.
- 100 Aethers with 98 bondable species, 20 standalone species, 22 one-stage families and 12 two-stage families.
- Original bundled art for every Aether and every generated v2.0 character design.
- Updated Field Atlas routes, arrival positions, habitat guidance and Tidewalk status.
- Visible routes, archways, directional markers and nearby destination prompts that preserve hidden Stonebreak passages.
- Guardian levels set once per save on area entry, based on the strongest party members within each guardian’s limits. Players can review levels and return later.
- Repeatable Rootsong practice doubles, free rest, and Lv. 15–18 wild encounters that change to Lv. 20–28 after the guardian.
- Visible wildlife ranges and bonding limits, with the required Trainer level shown for out-of-range encounters.
- Save-compatible adventure state with malformed temporary anchors discarded safely.

## Automated release checks

The current candidate has passed the following checks locally.

- 202 gameplay and regression tests, including exit prompts, guardian persistence, practice battles and bonding limits.
- Python compilation for game, tools and tests.
- Focused Ruff checks for F63, F7 and F82.
- Git whitespace validation.
- 100 Aether sprite export and non-empty image validation.
- 130 individual sprite sheets, two atlases and frame metadata.
- Coverage report, render benchmark and standalone Windows startup check with all 14 bundled audio files.

## Hands-on regression sequence

1. Continue the untouched current save copy and confirm save compatibility.
2. Use the Stonebreak entrance to reach Hushwater Mill.
3. Learn Bond Thread, solve the first bridge and restore the mill wheel.
4. Bond or battle the visible Reedpip and check its one-time state.
5. Enter Verdant Hollow, speak with Keeper Aria and open the root gate.
6. Enter Rootsong Sanctuary, raise the root bridge and learn Tidewalk.
7. Cross marked water with the companion visible and hidden.
8. Save and reload on water.
9. Check the guardian levels, decline, practice at the sign and return. Confirm the levels hold, then win and check the new wildlife range and one-time rewards.
10. Check the 100-entry iDentifi, new habitats, evolutions, sprites, audio and existing v1.x systems.

## Future proposals only

These ideas are not confirmed v2.0.0 content.

| Candidate | Focus | First playable test before expanding scope |
|---|---|---|
| Further field abilities | Emberlight, Volt Charge or vine clearing | Test one authored interaction and save/reload behavior before adding a new map-wide ability. |
| Saltwind rematches | Familiar trainers with revised teams | Test a separate post-story battle state that does not disturb existing defeat flags. |
| A larger field journal | Entry notifications, habitat notes and stronger quest history | Prototype the data shape against old saves before adding new interface pages. |
| v2.1 and beyond | Rare encounters and New Game Plus | Carry a completed save into a separate challenge slot without replacing the original. |

Trading and multiplayer remain separate ideas and are not dependencies for the single-player campaign.

Written by LJ "HawaiizFynest" Eblacas
