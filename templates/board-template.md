# Sunday Drift Board: {{week_start}} to {{week_end}}

<!-- One page max (≤ 60 lines). Exactly these four sections. Every number comes from board/board.csv. -->

## 1. Weekly Scorecard
| Habit | Target | Actual | Completion | Δ vs last week | Status | Evidence (dates & numbers) |
|---|---|---|---|---|---|---|
| {{habit}} | {{target_sum}} | {{actual_sum}} | {{completion_pct}}% | {{wow_delta_pct}} | {{status}} | {{evidence}} |

**Missing data:** {{missing_dates or "none"}}. These dates are not scored as misses.

## 2. Top Drift Signal
**{{top_habit}}: {{status}}** ({{actual_sum}} of {{target_sum}}, {{completion_pct}}%).
- Misses: {{miss_dates}} (longest streak: {{max_miss_streak}})
- Drift or recovery: {{one sentence; cite week-context.md if it applies}}

## 3. Recovery & Guardrail Check
- Rest days taken: {{count}} ({{dates}}). Floor is 2 per week.
- Nights under 6 h sleep: {{count}} ({{dates or "none"}})
- Make-up stacking detected: {{yes/no, with dates}}
- Calibration exceptions applied: {{CAL-NNN or "none"}}

## 4. Next Sunday Check-In
**{{next_sunday}}, 7:00 PM.** Log `logs/habits.csv` before then.
