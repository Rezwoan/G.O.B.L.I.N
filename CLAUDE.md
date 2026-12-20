# GOBLIN v2 — project rules (every session, every agent)

Goal: a Clash of Clans bot with ALL of ACBot's features (see `reference/ACBOT-ANALYSIS.md`), our own code and own templates.
Python first, Rust later where measured. The old GOBLIN (tkinter + Win32 + flow.json) is legacy and obsolete: do not build on it.

## Living plan (the plan must never go stale)
- `PLAN.md` is the single source of truth and is a LIVE document. Update it in the same change as the work, never "later".
- Keep three sections current: **Now** (the one thing in progress), **Next** (ordered, may be reshuffled), **Done** (with date + proof).
  Plus **Decisions** (what, why, date) and **Findings** (measured facts that changed the plan).
- When reality contradicts the plan (a method is too slow, the game UI differs, a feature is harder/easier), change the plan
  first, note the reason under Findings, then continue. Re-plan after every phase gate. Phases are hypotheses, not contracts.
- Work in short loops: pick the next smallest slice that gives a working, testable result; build; verify; update PLAN.md.
- End every session by making PLAN.md and the repo state sufficient for a fresh session to continue (no chat memory needed).

## Research before choosing (spikes)
- When a choice affects speed or reliability (screenshot method, input method, template matching, OCR, emulator control),
  run a small timed spike on THIS machine with at least two options, record numbers in `docs/research/<topic>.md`
  (method, ms per call, CPU, pros/cons, verdict), then pick. Use web search for current best practice first.
- Prefer measured results over assumptions. Re-run a spike if the environment changes (new emulator, new OS).

## Engineering rules
- Layers: `device/` (ADB, frames, input), `vision/` (matching, OCR, screen classifier), `engine/` (observe -> classify -> act,
  global interrupt/recovery table), `modules/` (farm, walls, clangames, donate, upgrades, multivillage, ...), `ui/` last.
- Each layer has a small interface and is testable alone. Most logic is tested offline: saved real frames + expected labels
  replayed with pytest (`tests/frames/`). No test that needs the live game unless marked `live`.
- Templates are our own, cut from real frames at the canonical resolution (currently 1920x1080). Never copy ACBot's images,
  code or decrypted data. `reference/` stays local and gitignored.
- Smallest change that works (ponytail). Mark real shortcuts with a `shortcut:` comment. No speculative abstractions.
- Python venv per project, pinned requirements. Keep Vision and Engine APIs pure so a unit can be ported to Rust later
  (use the rust-anything skill, one unit at a time, only when a measurement says it pays off).

## Safety with the real account
- Read-only capture (screenshots) is always fine. Do NOT send taps/swipes to the emulator on the user's real account
  without the user saying so in the current session (or using a test account). Say what you are about to tap first.
- The bot must back off on anything unknown: unknown screen -> stop and log, never guess-tap.

## Git / machines
- Two machines (Mac home, Linux laptop office): commit WIP to a feature branch and push before handover; merge on arrival.
- Commit message ends with exactly `Committed-by: macOS Claude` (or `Omarchy Claude` on the laptop). No other attribution lines.
- Run `graphify update .` after code changes if `graphify-out/` exists.
