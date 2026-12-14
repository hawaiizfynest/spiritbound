# Spiritbound development plan

**Current milestone: v2.1.0 — The Adventure Expansion, local playtest build**

## v2.1.0 implemented content

- The Lantern Run, an optional side quest from Herbalist Fen after the Rootsong Guardian. The world now has 20 areas, three main quests and 17 side quests.
- Vinecall, Emberlight and Volt Charge, plus a six-entry illustrated Field Abilities menu with sources and interaction instructions.
- Wickroot Cellar and Grove Coilworks: two hidden treasure rooms with moving light, torches, a pushable stone, a reset switch, a pressure plate and a pump that brings lilies back to Verdant Hollow.
- New optional caches on Whisper Route and Frostmere Trail. Discovered passages have visible arches, destination prompts and unrestricted return stairs.
- One-time lead Aether EXP at new and existing puzzle milestones, with normal evolution, move decisions and iDentifi updates. Existing solved puzzles remain solved without a second payout.
- Practice and rest at Whisper Route, Saltwind Breakwater and Frostmere Trail. The Rootsong sign, authored encounters and guardian level rules are preserved.
- Field Atlas quest guidance, practice markers and room progress. Existing slots use the same save format; puzzle positions, tools and one-time rewards persist per slot.

The release workflow runs when LJ pushes an unpublished version to `main` through GitHub Desktop. Local testing does not publish a release.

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

- 210 gameplay and regression tests, including the complete guided Lantern Run, blocked shortcuts, field EXP, reset access, save recovery and regional practice.
- Python compilation for game, tools and tests.
- Focused Ruff checks for F63, F7 and F82.
- Git whitespace validation.
- 100 Aether sprite export and non-empty image validation.
- 130 individual sprite sheets, two atlases and frame metadata.
- Coverage report, render benchmark and standalone Windows startup check with all 14 bundled audio files.

## v2.1.0 hands-on playtest

1. Continue a **copy** of a v2.0.0 slot. Check party, inventory, tracked mission and guardian progress. Browse locked and learned tools in **Pause → Field Abilities**.
2. After the Rootsong Guardian, turn in any outstanding report to Keeper Aria. Talk to Herbalist Fen at the east pond and track **The Lantern Run**. Check that unrelated tracking stays intact until you switch it.
3. Find the vines in the upper mill yard. Check the hidden entrance before and after Vinecall, the free return route, the light radius and the wrong-order torch hint. Save with one torch burning, reload and finish the room.
4. Check both chests and learn Volt Charge. Visit Hollow Grove, power the lift, push the stone off course and use the circular reset. Save during a push sequence, reload and open the pump hall. Confirm the switch cannot reset a solved plate.
5. Restore the pump, search both sides of the hall and return to Fen. Check the pond, quest reward, all six abilities and persistence. Revisit both rooms and verify rewards do not repeat.
6. Look for optional discoveries on Whisper Route and Frostmere Trail. At each new practice sign, check both levels, a loss, a win and free healing. Verify the established guardian challenge stays fixed.

## v2.0.0 regression sequence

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

These ideas are not included in v2.1.0 or scheduled for a particular release.

| Candidate | Focus | First playable test before expanding scope |
|---|---|---|
| More visible wildlife | Aethers reacting to nearby travelers | Test one roaming encounter without blocking a route or losing a one-time bond. |
| Saltwind rematches | Familiar trainers with revised teams | Test a separate post-story battle state that does not disturb existing defeat flags. |
| A larger field journal | Entry notifications, habitat notes and stronger quest history | Prototype the data shape against old saves before adding new interface pages. |
| Replay options | Rare encounters and New Game Plus | Carry a completed save into a separate challenge slot without replacing the original. |

Trading and multiplayer remain separate ideas and are not dependencies for the single-player campaign.

Written by LJ "HawaiizFynest" Eblacas
