# Automation — Weekly Schedule & Handoff

## Trigger
- **Scheduled:** every Sunday at 7:00 PM (local time) in the Claude desktop app, running `/weekly-drift`.
- **Manual:** run `/weekly-drift` yourself once Sunday's numbers are logged.

> This file documents the schedule. It does not create the scheduled task. Set that up separately
> in the desktop app.

## Pre-check (the run stops if any of these fail)
1. `logs/habits.csv` exists and was modified within the last 7 days.
2. Its SHA-256 hash is **not** already in `memory/process.md` with verifier status `CONFIRMED`.
3. `python board/rebuild_board.py` exits with code 0 (columns and dates are valid).

If a pre-check fails, the harness writes nothing and reports which check failed.

## What the harness does
Validate → score → apply rubric and calibration → write board and two drafts → verifier audit →
fix until `CONFIRMED` (max 3 rounds) → append to `memory/process.md`.

## Four steps that stay with you
1. **Log the week.** Drop the updated `habits.csv` (and optional `week-context.md`) into `logs/`
   before Sunday evening.
2. **Review the verified board.** Read `board/weekly-board.md` and check that the flagged drift
   matches how the week actually felt.
3. **Approve or adapt the drafts.** Pick `drafts/draft-1.md` or `drafts/draft-2.md` for Monday
   morning, or edit them to fit your calendar.
4. **Calibrate false alarms.** If a dip was caused by planned travel, rest, or exams, run
   `/calibrate <habit> <date> "<what it got wrong>"` so future Sundays are smarter.
