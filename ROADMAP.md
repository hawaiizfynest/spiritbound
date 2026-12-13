# Spiritbound development plan

**Kickoff: December 13, 2026 · v1.3.0 — The Companion Update**

The first milestone is a round trip: take an Aether out of reserve, give it a name, walk together, then save and reload with that same companion beside you. [Release history](README.md#update-history) records shipped versions. This plan describes targets, not publication dates.

## Development timeline

- **December 13 — local candidate.** Add save recovery before storage transfers, then build profiles, walking and battle poses, quests and atlas routes. Verify with a copy of an existing save and produce a standalone Windows build.
- **Next three playtest sessions — release review.** Follow the checks below. Day 1 focuses on saves and menus, Day 2 on movement and quest progression, Day 3 on the packaged game. Address blockers before publishing.
- **First week after publication — stability review.** Prioritize reports of lost progress, blocked paths, inaccessible controls and rendering issues. Decide whether a patch is needed before starting new content.
- **Next development cycle — choose one prototype.** Start with the Saltwind weather experiment unless playtest feedback points to a higher priority. Expand it only if the existing quest routes still work.

## Companion Update playtest timeline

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
| v1.4 · Living World | Weather, NPC routines, customization and town activities | A rainy day in Saltwind changes encounters and a fishing event without making quest givers unreachable. |
| v1.5 · Adventure Mechanics | Field abilities, hidden routes and puzzles | Revisit one earlier route to open a shortcut. Story progress must not depend on keeping a particular species in the party. |
| v2.0 · Echoes Beyond the Spring | New regions, Aethers and an ongoing story | Prototype Verdant Hollow with one settlement, dungeon and guardian before committing to a five-region expansion. |
| v2.1 and beyond | Rematches, rare encounters, New Game Plus | Carry a completed save into a separate challenge slot without replacing the original. |

### Planning windows after v1.3.0

Use these as review checkpoints, not deadlines. Each assumes active development and playtest feedback; a failed check takes priority over starting the next phase.

- **Week 1:** triage the Companion Update and fix save, movement or controls regressions first.
- **Weeks 2–3:** try rain and one weather-dependent event at Saltwind. Review before extending weather to other regions.
- **Weeks 4–6:** if that prototype works, try NPC routines and one repeatable activity. Decide what belongs in a Living World release.
- **Following cycle:** test one field ability and one optional shortcut before planning a wider puzzle system. Estimate a new region only after those mechanics are stable.

Trading and multiplayer remain separate ideas; neither is a dependency for the single-player campaign.

Written by LJ "HawaiizFynest" Eblacas
