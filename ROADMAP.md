# Spiritbound development plan

**Current milestone: v1.5.0 — The Adventure Mechanics Update**

[The Living World Update](https://github.com/hawaiizfynest/spiritbound/releases/tag/v1.4.0) shipped December 13, 2026. This build introduces one story-earned field ability, one optional cave and a shortcut. See the [update history](README.md#update-history) for build notes and [Releases](https://github.com/hawaiizfynest/spiritbound/releases) for published downloads.

## Development timeline

- **December 13 — local build.** [Stonebreak and Echo Cut](README.md#stonebreak-and-echo-cut) use per-slot flags. Existing journeys with a win against Sela can start at the rock. No species, move, or follower setting is required.
- **Playtest 1 · 5 minutes.** Track The Singing Cut from Whisper Route on a copy of an older save. Check the rock prompt with a non-Terra lead and the follower hidden. Make sure a journey before Sela’s battle still gets a locked message.
- **Playtest 2 · 5–10 minutes.** Read the tablet, cancel a hint, strike a crystal, save and reload. Check the same lights in the room and atlas. Try a hint and listen for three different notes. Confirm the south exit works before solving.
- **Playtest 3 · 5–10 minutes.** Open both chests. Try the arches in both directions, report to Sela, save, and revisit. Check that the doors remain open, prizes do not repeat, and the Tidevault, Spring and Frostmere still require their story unlocks.
- **After publication.** Check feedback on the hint system, audio levels, route clarity and older saves before extending the field abilities.

## Living World regression checklist

- Check coastal weather and repeatable fishing rewards. Verify that residents still have reachable quest markers.
- **Playtest 1 · 5 minutes.** Continue a copy of an older save. Change your appearance in Pause → Wardrobe. Rotate, cancel, then apply a different look. Check it outdoors and indoors.
- **Playtest 2 · 10–15 minutes.** Track The Rainbell Derby after Tavi’s Shoalfin quest. Use the blue fish board to wait for rain. Bond at the pier, save after one stamp, restart, then finish the pair. Check the Rainbell coat and report to Tavi. A second round should pay items but not a second quest reward.
- **Playtest 3 · 5 minutes.** Follow Pell or Tavi as they move. Try crossing their path. Check that the atlas, local prompts and encounter previews agree across weather changes, and verify controller input.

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
| Further field abilities | Tidewalk, Emberlight, Volt Charge or vine clearing | Try one optional water crossing and verify safe return, reload and companion placement before adding more crossings. |
| v2.0 · Echoes Beyond the Spring | New regions, Aethers and an ongoing story | Prototype Verdant Hollow with one settlement, dungeon and guardian before committing to a five-region expansion. |
| v2.1 and beyond | Rematches, rare encounters, New Game Plus | Carry a completed save into a separate challenge slot without replacing the original. |

### Planning windows after v1.5.0

Use these as review checkpoints, not deadlines. Each assumes active development and playtest feedback; a failed check takes priority over starting the next phase.

- **Week 1:** prioritize Echo Cut playtest feedback and any regressions.
- **Following cycle:** decide whether another small field puzzle is useful before estimating the first new region. Fast travel and the other field abilities remain proposals.

Trading and multiplayer remain separate ideas; neither is a dependency for the single-player campaign.

Written by LJ "HawaiizFynest" Eblacas
