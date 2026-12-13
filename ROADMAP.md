# Spiritbound development plan

**Current milestone: v1.4.0 — The Living World Update**

[The Companion Update](https://github.com/hawaiizfynest/spiritbound/releases/tag/v1.3.0) shipped December 13, 2026. The next milestone is a rainy fishing trip: find Tavi, earn derby stamps, unlock a coat, then save and reload with the same look. See the [update history](README.md#update-history) for build notes and [Releases](https://github.com/hawaiizfynest/spiritbound/releases) for published downloads.

## Development timeline

- **December 13 — local build.** Test coastal weather and repeatable fishing rewards before extending the forecast to Vale and Whisper Route. Verify that residents still have reachable quest markers.
- **Playtest 1 · 5 minutes.** Continue a copy of an older save. Change your appearance in Pause → Wardrobe. Rotate, cancel, then apply a different look. Check it outdoors and indoors.
- **Playtest 2 · 10–15 minutes.** Track The Rainbell Derby after Tavi’s Shoalfin quest. Use the blue fish board to wait for rain. Bond at the pier, save after one stamp, restart, then finish the pair. Check the Rainbell coat and report to Tavi. A second round should pay items but not a second quest reward.
- **Playtest 3 · 5 minutes.** Follow Pell or Tavi as they move. Try crossing their path. Check that the atlas, local prompts and encounter previews agree across weather changes, and verify controller input.
- **After publication.** Review save issues, blocked routes and reward balance before deciding whether to patch or prototype a field ability.

## Companion Update regression checklist

Each phase depends on the previous one. The time windows below are a suggested hands-on playtest schedule for a release candidate, not a countdown to an automatic push. Stop at the first failed check and retest after a fix.

| Order | Deliverable | Playtest window | Sign-off check |
|---|---|---|---|
| 1 | Per-slot backups and save migration | Day 1 · 10 min | Use copies of a pre-update save and a fresh slot. Save twice, test a damaged primary in a throwaway folder, and confirm Continue offers the correct backup. |
| 2 | Aether Sanctuary at Vale Clinic | Day 1 · 15 min | Deposit, withdraw and exchange with a full party. Find a reserve by name, level and element. Keep the last healthy partner and all held charms. |
| 3 | Party cards and individual profiles | Day 1 · 15 min | Give two of the same species different names, favorite one, try releasing it, and confirm both keep their traits after a reload. |
| 4 | Animated companions and friendship | Day 2 · 20 min | Walk, run, reverse direction, cross doors, battle, change leads, and toggle following. Check that no companion blocks an exit or attracts encounters. |
| 5 | Two side quests and Field Atlas routes | Day 2 · 20 min | Track each offer, complete the companion interactions, collect each reward once and check the journal after reloading. |
| 6 | Release candidate | Day 3 · 15 min | Play the standalone EXE with keyboard and controller, listen for music and effects, then check the chosen slot and its backup. |

**Before publishing:** require passing gameplay, recovery and atlas tests, current sprite sheets, a clean lint and coverage run, and an isolated smoke test of the one-file Windows build. Verify that the target tag is unused. After hands-on approval, LJ commits and pushes in GitHub Desktop. Verify the new tag, release, and executable before calling the update live.

## Later milestones — proposals only

| Candidate | Focus | First playable test before expanding scope |
|---|---|---|
| v1.5 · Adventure Mechanics | Field abilities, hidden routes and puzzles | Revisit one earlier route to open a shortcut. Story progress must not depend on keeping a particular species in the party. |
| v2.0 · Echoes Beyond the Spring | New regions, Aethers and an ongoing story | Prototype Verdant Hollow with one settlement, dungeon and guardian before committing to a five-region expansion. |
| v2.1 and beyond | Rematches, rare encounters, New Game Plus | Carry a completed save into a separate challenge slot without replacing the original. |

### Planning windows after v1.4.0

Use these as review checkpoints, not deadlines. Each assumes active development and playtest feedback; a failed check takes priority over starting the next phase.

- **Week 1:** prioritize Living World playtest feedback and any regressions.
- **Following cycle:** test one field ability and one optional shortcut. Estimate a new region only after those mechanics are stable.

Trading and multiplayer remain separate ideas; neither is a dependency for the single-player campaign.

Written by LJ "HawaiizFynest" Eblacas
