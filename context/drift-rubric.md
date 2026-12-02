# Drift Rubric

This file is the only source of status rules. The agent never edits it. Approved exceptions live in
`memory/calibration.md` and are applied on top of these rules.

## 1. Completion
```
completion_pct = sum(actual) / sum(target) × 100      (logged days only)
```
- Weekly-count habits (`workout`, `study_block`): `target` = 1 on planned days, 0 on rest/unplanned days.
- Daily habits (`steps`, `sleep_hours`): `target` is the daily goal on every logged day.
- If `sum(target)` = 0 for a habit, the status is **No Plan**, not a drift.

## 2. Status bands (no gaps)
| Status | Completion | Severity rank |
|---|---|---|
| **Reset Needed** | < 70% | 3 |
| **Mild Drift** | 70% – 89.9% | 2 |
| **On Track** | ≥ 90% | 1 |

## 3. Streak overrides (raise the status, never lower it)
A **miss** is a logged day where `target > 0` and `actual < target`.
- **2 misses in a row** → at least **Mild Drift**
- **3+ misses in a row** → **Reset Needed**

"In a row" means consecutive *logged days on which the habit had a target > 0*:
- Days with `target` = 0 (rest/unplanned) are skipped. They neither break nor extend a streak.
- **Missing days** (no rows at all) are skipped. They neither break nor extend a streak, and they
  are never counted as misses.

## 4. Missing data
- Any date in the 7-day window with no rows is shown on the board as **Missing data: YYYY-MM-DD**.
- A habit missing on a date where other habits are logged is also flagged as missing for that habit.
- Missing data is never described as low effort.

## 5. Drift vs. recovery (judgment step — Opus)
After the numbers are scored, check `logs/week-context.md` and `memory/calibration.md`:
- If a dip lines up with documented travel, illness, an exam, or a planned deload, keep the
  computed status but add the label *"likely recovery — see week-context"*.
- The judgment never changes the numbers or the status band. It only changes the wording and which
  habit is chosen as the Top Drift Signal.

## 6. Sort order
Severity rank (descending) → completion_pct (ascending) → habit name.
