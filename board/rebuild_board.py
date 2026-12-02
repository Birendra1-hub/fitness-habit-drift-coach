"""Deterministic weekly drift scorer.

Reads logs/habits.csv (read-only), applies context/drift-rubric.md numeric rules,
and writes board/board.csv sorted from highest drift severity to lowest.

Usage:
    python board/rebuild_board.py [--csv logs/habits.csv] [--out board/board.csv]

Exit codes: 0 = ok, 2 = validation error (nothing written).
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REQUIRED_COLUMNS = ["date", "category", "habit", "target", "actual", "note"]
OUT_COLUMNS = [
    "week_start", "week_end", "habit", "category", "days_logged", "target_sum",
    "actual_sum", "completion_pct", "prev_completion_pct", "wow_delta_pct",
    "max_miss_streak", "miss_dates", "missing_dates", "status", "severity",
]

# Rubric bands (context/drift-rubric.md §2). Do not edit here without /calibrate approval.
ON_TRACK_MIN = 90.0
MILD_DRIFT_MIN = 70.0
SEVERITY = {"Reset Needed": 3, "Mild Drift": 2, "On Track": 1, "No Plan": 0}


def fail(msg: str) -> None:
    print(f"VALIDATION ERROR: {msg}", file=sys.stderr)
    sys.exit(2)


def load_and_validate(csv_path: Path) -> pd.DataFrame:
    if not csv_path.exists():
        fail(f"{csv_path} not found")
    df = pd.read_csv(csv_path, dtype={"note": str}, keep_default_na=False)
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        fail(f"missing required columns: {missing_cols}")
    if df.empty:
        fail("CSV has no rows")

    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
    if df["date"].isna().any():
        fail("one or more dates are not in YYYY-MM-DD format")
    for col in ("target", "actual"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
        if df[col].isna().any():
            bad = df.loc[df[col].isna()].index.tolist()
            fail(f"non-numeric or empty '{col}' at row(s) {[i + 2 for i in bad]}")
        if (df[col] < 0).any():
            fail(f"negative values in '{col}'")

    dupes = df.duplicated(subset=["date", "habit"], keep=False)
    if dupes.any():
        rows = df.loc[dupes, ["date", "habit"]].astype(str).values.tolist()
        fail(f"duplicate date/habit rows: {rows}")

    span = (df["date"].max() - df["date"].min()).days
    if span > 6:
        fail(f"log spans {span + 1} days; expected a single 7-day week")
    return df


def week_window(df: pd.DataFrame) -> pd.DatetimeIndex:
    """Monday-to-Sunday window containing the earliest logged date."""
    start = df["date"].min()
    start = start - pd.Timedelta(days=start.weekday())
    return pd.date_range(start, periods=7, freq="D")


def max_miss_streak(rows: pd.DataFrame) -> int:
    """Consecutive misses over logged days with target > 0 (rubric §3).

    Rest/unplanned days (target == 0) and missing days are simply absent from
    the sequence, so they neither break nor extend a streak.
    """
    best = cur = 0
    for _, r in rows[rows["target"] > 0].sort_values("date").iterrows():
        if r["actual"] < r["target"]:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return best


def classify(pct: float | None, streak: int) -> str:
    if pct is None:
        return "No Plan"
    if pct >= ON_TRACK_MIN:
        status = "On Track"
    elif pct >= MILD_DRIFT_MIN:
        status = "Mild Drift"
    else:
        status = "Reset Needed"
    # Streak overrides only raise severity.
    if streak >= 3:
        status = "Reset Needed"
    elif streak >= 2 and SEVERITY[status] < SEVERITY["Mild Drift"]:
        status = "Mild Drift"
    return status


def previous_completion(out_path: Path, week_start: str) -> dict[str, float]:
    """Read last week's completion_pct from the existing board before overwriting."""
    if not out_path.exists():
        return {}
    try:
        prev = pd.read_csv(out_path)
    except (pd.errors.EmptyDataError, pd.errors.ParserError):
        return {}
    if prev.empty or "week_start" not in prev.columns:
        return {}
    prev = prev[prev["week_start"].astype(str) < week_start]
    if prev.empty:
        return {}
    return dict(zip(prev["habit"], prev["completion_pct"]))


def fmt_dates(dates) -> str:
    return ";".join(d.strftime("%Y-%m-%d") for d in sorted(dates))


def build(df: pd.DataFrame, prev: dict[str, float]) -> pd.DataFrame:
    window = week_window(df)
    logged_dates = set(df["date"])
    records = []
    for habit, rows in df.groupby("habit"):
        habit_dates = set(rows["date"])
        missing = [d for d in window if d not in habit_dates]
        t_sum = float(rows["target"].sum())
        a_sum = float(rows["actual"].sum())
        pct = round(a_sum / t_sum * 100, 1) if t_sum > 0 else None
        streak = max_miss_streak(rows)
        misses = rows[(rows["target"] > 0) & (rows["actual"] < rows["target"])]["date"]
        status = classify(pct, streak)
        p = prev.get(habit)
        delta = round(pct - float(p), 1) if (p is not None and pct is not None and pd.notna(p)) else None
        records.append({
            "week_start": window[0].strftime("%Y-%m-%d"),
            "week_end": window[-1].strftime("%Y-%m-%d"),
            "habit": habit,
            "category": rows["category"].iloc[0],
            "days_logged": len(habit_dates),
            "target_sum": round(t_sum, 2),
            "actual_sum": round(a_sum, 2),
            "completion_pct": pct,
            "prev_completion_pct": p if p is not None else "n/a",
            "wow_delta_pct": delta if delta is not None else "n/a",
            "max_miss_streak": streak,
            "miss_dates": fmt_dates(misses),
            "missing_dates": fmt_dates(missing),
            "status": status,
            "severity": SEVERITY[status],
        })
    board = pd.DataFrame.from_records(records, columns=OUT_COLUMNS)
    board["_pct_sort"] = board["completion_pct"].fillna(float("inf"))
    board = board.sort_values(["severity", "_pct_sort", "habit"], ascending=[False, True, True])
    board = board.drop(columns="_pct_sort").reset_index(drop=True)

    no_rows = [d for d in window if d not in logged_dates]
    if no_rows:
        print(f"MISSING DATA (no rows at all): {fmt_dates(no_rows)}")
    return board


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", default=str(ROOT / "logs" / "habits.csv"))
    ap.add_argument("--out", default=str(ROOT / "board" / "board.csv"))
    args = ap.parse_args()

    csv_path, out_path = Path(args.csv), Path(args.out)
    df = load_and_validate(csv_path)
    week_start = week_window(df)[0].strftime("%Y-%m-%d")
    board = build(df, previous_completion(out_path, week_start))
    board.to_csv(out_path, index=False)

    digest = hashlib.sha256(csv_path.read_bytes()).hexdigest()[:16]
    print(f"csv={csv_path.name} sha256={digest} week={week_start}")
    print(board[["habit", "target_sum", "actual_sum", "completion_pct",
                 "max_miss_streak", "status"]].to_string(index=False))


if __name__ == "__main__":
    main()
