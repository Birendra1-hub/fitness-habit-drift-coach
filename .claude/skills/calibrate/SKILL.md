---
name: calibrate
description: Record an approved exception or rubric refinement in memory/calibration.md. Use only when the user explicitly runs /calibrate with a row reference and a one-sentence explanation of what the harness got wrong.
argument-hint: <habit> <date|week_start> "<what the harness got wrong>"
disable-model-invocation: true
---

# /calibrate

## Required input
- **Row reference**: a habit plus a date or week_start that exists in `board/board.csv`
  (for example `study_block 2026-11-23`).
- **One-sentence explanation** of what the harness got wrong.

If either is missing, ask for it and stop. Do not guess.

## Steps
1. Look up the referenced row in `board/board.csv`. If it doesn't exist, say so and stop.
2. Draft **one** calibration entry in the format at the top of `memory/calibration.md`:
   - Scope it as narrowly as possible. Default to one-time unless the user says "always",
     "every finals week", or similar.
   - Never propose changes to `context/drift-rubric.md` itself. Calibration sits on top of it.
   - Never loosen the no-go rules (rest days, make-up stacking, guilt language).
3. Show the user the exact entry text and ask: **"Save this to memory/calibration.md? (yes/no)"**
4. Only after an explicit **yes**, append the entry with the next `CAL-NNN` number and
   `Approved by user: yes`. On anything else, save nothing.
5. Confirm what was saved, and say it applies from the next `/weekly-drift` run. Past boards are
   not regenerated.
