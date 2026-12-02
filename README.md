# Fitness & Habit Drift Coach

A personal Claude Code harness that keeps weekly workouts, daily steps, sleep, and study blocks
consistent during busy grad-school weeks. Every Sunday it reads the past seven days of logs,
produces a one-page drift board, and drafts two short adjustment notes. Every workout, rest day,
and schedule decision stays with you.

Standing orders for the agent are in [CLAUDE.md](CLAUDE.md).

## Quick start
```bash
python -m pip install -r requirements.txt
python -m pytest tests/                 # scorer tests (self-contained)
# 1. drop this week's logs/habits.csv (and optional logs/week-context.md)
# 2. in Claude Code:
/weekly-drift
```

## Layout (6 layers)
| Layer | Path | Purpose |
|---|---|---|
| 1 · Context | `CLAUDE.md`, `AGENTS.md`, `context/` | Rules, baselines (`profile.md`), status rules (`drift-rubric.md`), ideal week, past check-in notes for tone |
| 2 · Tools | `logs/`, `board/rebuild_board.py`, `board/board.csv`, `drafts/` | Read-only inputs, deterministic pandas scorer, scored table, draft output |
| 3 · Output | `templates/`, `.claude/skills/weekly-drift/` | Fixed board and draft templates; the `/weekly-drift` sequence |
| 4 · Verification | `.claude/agents/verifier.md` | Read-only auditor that returns `CONFIRMED` or line-level faults |
| 5 · Memory | `memory/`, `.claude/skills/calibrate/` | Append-only run log; approved exceptions via `/calibrate` |
| 6 · Automation | `automation/schedule.md` | Sunday 7 PM trigger, pre-checks, your four handoff steps |
| — | `tests/test_rebuild_board.py` | pytest suite for the scorer |

## Logging format (`logs/habits.csv`)
```csv
date,category,habit,target,actual,note
2026-11-23,fitness,workout,1,1,upper body strength 45 min
2026-11-23,fitness,steps,8000,9120,walked to campus
2026-11-23,health,sleep_hours,7,7.2,
2026-11-23,study,study_block,1,1,lit review 90 min
```
- One row per habit per day. Dates are `YYYY-MM-DD` within a single Monday–Sunday week.
- `workout` and `study_block`: `target` is `1` on planned days and `0` on rest/unplanned days.
- `steps` and `sleep_hours`: `target` is the daily goal (8000 / 7).
- A day you forget to log is fine. It shows as **missing data**, never as a miss.

## Scoring (summary of `context/drift-rubric.md`)
`completion = sum(actual) ÷ sum(target)` over logged days.

| Status | Completion | Streak override |
|---|---|---|
| On Track | ≥ 90% | |
| Mild Drift | 70–89.9% | 2 misses in a row |
| Reset Needed | < 70% | 3+ misses in a row |

Rest days and missing days are skipped when counting streaks.

## Your weekly steps
1. Log the week in `logs/`.
2. Review `board/weekly-board.md`.
3. Pick or edit `drafts/draft-1.md` / `drafts/draft-2.md`.
4. Run `/calibrate <habit> <date> "<what it got wrong>"` for false alarms.

## Permissions
`.claude/settings.json` denies agent writes to `logs/`, `context/`, and `templates/`, and blocks
web access. To change those files, edit them yourself. Claude cannot.
