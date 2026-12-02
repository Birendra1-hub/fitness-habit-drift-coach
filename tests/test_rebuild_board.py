"""Tests for board/rebuild_board.py.

Self-contained: every test writes its own CSV to a temp dir, so nothing in
logs/ or board/ is read or modified.

Run: python -m pytest tests/
"""
from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "board" / "rebuild_board.py"
sys.path.insert(0, str(ROOT / "board"))

import rebuild_board as rb  # noqa: E402

HEADER = "date,category,habit,target,actual,note\n"

# Sample week from the plan: Mon 2026-11-23 to Sun 2026-11-29, Thu 11-26 missing.
SAMPLE_WEEK = HEADER + """\
2026-11-23,fitness,workout,1,1,upper body strength 45 min
2026-11-23,fitness,steps,8000,9120,walked to campus
2026-11-23,health,sleep_hours,7,7.2,
2026-11-23,study,study_block,1,1,lit review 90 min
2026-11-24,fitness,workout,1,1,30 min run
2026-11-24,fitness,steps,8000,8450,
2026-11-24,health,sleep_hours,7,7.0,
2026-11-24,study,study_block,1,0,TA grading ran long
2026-11-25,fitness,workout,0,0,planned rest day
2026-11-25,fitness,steps,8000,7600,packing for travel
2026-11-25,health,sleep_hours,7,6.8,early flight prep
2026-11-25,study,study_block,1,0,travel day
2026-11-27,fitness,workout,1,0,tired after travel - skipped
2026-11-27,fitness,steps,8000,8800,walked around town with family
2026-11-27,health,sleep_hours,7,7.5,
2026-11-27,study,study_block,0,0,not planned
2026-11-28,fitness,workout,1,1,lower body strength 40 min
2026-11-28,fitness,steps,8000,10230,
2026-11-28,health,sleep_hours,7,8.1,
2026-11-28,study,study_block,0,0,not planned
2026-11-29,fitness,workout,0,0,planned rest day
2026-11-29,fitness,steps,8000,7900,return travel
2026-11-29,health,sleep_hours,7,7.3,
2026-11-29,study,study_block,1,1,project draft 60 min
"""


def run(tmp_path: Path, csv_text: str, out_name: str = "board.csv"):
    csv = tmp_path / "habits.csv"
    csv.write_text(csv_text, encoding="utf-8")
    out = tmp_path / out_name
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--csv", str(csv), "--out", str(out)],
        capture_output=True, text=True,
    )
    return proc, out


# ---------- end-to-end on the sample week ----------

def test_sample_week_scores_and_order(tmp_path):
    proc, out = run(tmp_path, SAMPLE_WEEK)
    assert proc.returncode == 0, proc.stderr
    board = pd.read_csv(out)
    assert board["habit"].tolist() == ["study_block", "workout", "sleep_hours", "steps"]
    got = board.set_index("habit")
    assert got.loc["study_block", "completion_pct"] == 50.0
    assert got.loc["study_block", "status"] == "Reset Needed"
    assert got.loc["workout", "completion_pct"] == 75.0
    assert got.loc["workout", "status"] == "Mild Drift"
    assert got.loc["sleep_hours", "completion_pct"] == 104.5
    assert got.loc["steps", "actual_sum"] == 52100
    assert set(got["status"].loc[["sleep_hours", "steps"]]) == {"On Track"}


def test_missing_day_flagged_not_counted_as_miss(tmp_path):
    proc, out = run(tmp_path, SAMPLE_WEEK)
    assert "MISSING DATA (no rows at all): 2026-11-26" in proc.stdout
    board = pd.read_csv(out, keep_default_na=False)
    assert (board["missing_dates"] == "2026-11-26").all()
    assert not board["miss_dates"].str.contains("2026-11-26").any()
    assert (board["days_logged"] == 6).all()


def test_first_run_has_no_wow_delta(tmp_path):
    _, out = run(tmp_path, SAMPLE_WEEK)
    board = pd.read_csv(out, dtype=str, keep_default_na=False)
    assert (board["wow_delta_pct"] == "n/a").all()


def test_wow_delta_uses_previous_week(tmp_path):
    run(tmp_path, SAMPLE_WEEK)
    # Next week: same data shifted 7 days, with every planned study block done.
    df = pd.read_csv(io.StringIO(SAMPLE_WEEK), keep_default_na=False)
    df["date"] = (pd.to_datetime(df["date"]) + pd.Timedelta(days=7)).dt.strftime("%Y-%m-%d")
    df.loc[(df["habit"] == "study_block") & (df["target"] == 1), "actual"] = 1
    week2 = df.to_csv(index=False)
    proc, out = run(tmp_path, week2)
    assert proc.returncode == 0, proc.stderr
    got = pd.read_csv(out).set_index("habit")
    assert got.loc["study_block", "completion_pct"] == 100.0
    assert float(got.loc["study_block", "wow_delta_pct"]) == 50.0
    assert float(got.loc["workout", "wow_delta_pct"]) == 0.0


# ---------- validation ----------

@pytest.mark.parametrize("csv_text, msg", [
    ("date,habit,target\n2026-11-23,steps,8000\n", "missing required columns"),
    (HEADER, "no rows"),
    (HEADER + "11/23/2026,fitness,steps,8000,9000,\n", "YYYY-MM-DD"),
    (HEADER + "2026-11-23,fitness,steps,8000,,\n", "non-numeric or empty 'actual'"),
    (HEADER + "2026-11-23,fitness,steps,8000,-5,\n", "negative"),
    (HEADER + "2026-11-23,fitness,steps,8000,9000,\n2026-11-23,fitness,steps,8000,9100,\n",
     "duplicate"),
    (HEADER + "2026-11-23,fitness,steps,8000,9000,\n2026-12-01,fitness,steps,8000,9000,\n",
     "single 7-day week"),
])
def test_validation_errors_exit_2_and_write_nothing(tmp_path, csv_text, msg):
    proc, out = run(tmp_path, csv_text)
    assert proc.returncode == 2
    assert msg in proc.stderr
    assert not out.exists()


# ---------- rubric unit tests ----------

@pytest.mark.parametrize("pct, streak, expected", [
    (100.0, 0, "On Track"),
    (90.0, 0, "On Track"),        # boundary: >= 90 is On Track
    (89.9, 0, "Mild Drift"),
    (70.0, 0, "Mild Drift"),      # boundary: >= 70 is Mild Drift
    (69.9, 0, "Reset Needed"),
    (95.0, 2, "Mild Drift"),      # 2-miss streak raises On Track
    (80.0, 3, "Reset Needed"),    # 3-miss streak raises Mild Drift
    (50.0, 2, "Reset Needed"),    # streak never lowers severity
    (None, 0, "No Plan"),
])
def test_classify(pct, streak, expected):
    assert rb.classify(pct, streak) == expected


def _rows(pairs):
    return pd.DataFrame({
        "date": pd.date_range("2026-11-23", periods=len(pairs)),
        "target": [t for t, _ in pairs],
        "actual": [a for _, a in pairs],
    })


def test_streak_skips_rest_days():
    # miss, rest, miss, miss -> rest day doesn't break the streak -> 3
    assert rb.max_miss_streak(_rows([(1, 0), (0, 0), (1, 0), (1, 0)])) == 3


def test_streak_resets_on_hit():
    assert rb.max_miss_streak(_rows([(1, 0), (1, 0), (1, 1), (1, 0)])) == 2


def test_streak_skips_missing_days():
    rows = _rows([(1, 0), (1, 0), (1, 0)])
    rows.loc[2, "date"] = pd.Timestamp("2026-11-26")  # gap on 11-25 (missing day)
    assert rb.max_miss_streak(rows) == 3


def test_no_plan_when_all_targets_zero(tmp_path):
    csv = HEADER + "2026-11-23,fitness,workout,0,0,rest\n2026-11-24,fitness,workout,0,0,rest\n"
    proc, out = run(tmp_path, csv)
    assert proc.returncode == 0
    assert pd.read_csv(out)["status"].iloc[0] == "No Plan"
