# Process Log (append-only)

One row per `/weekly-drift` run. Never edit or delete existing rows. Before scoring, check the
`csv_sha256` column: if this week's hash is already here with status `CONFIRMED`, stop and tell
the user it was already processed.

| run_date | csv_file | csv_sha256 | week_start | top_drift | verifier | notes |
|---|---|---|---|---|---|---|
| 2026-12-02 | habits.csv | 1b254e76239f7e26 | 2026-11-23 | study_block / Reset Needed | CONFIRMED | missing 2026-11-26; verifier round 2 |
