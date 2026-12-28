#!/usr/bin/env python3
"""One-variable retest for the report.

Only max_gap_s changes (0.2 s -> 0.6 s); everything else (goal, event time,
stream, other thresholds) is identical.  The input is the task3_gap copy of the
real stream, where samples 41.0-41.5 s are removed.  With 0.2 s the 0.5 s gap
resets the stop timer; with 0.6 s it does not.  Results are stored separately
in results/retest_before and results/retest_after.
"""
import csv
import json
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
WK = HERE.parent
sys.path.insert(0, str(HERE))
from week5_core import ArrivalTracker  # noqa: E402

BASE_T = 1_000_000_000_000
CFG = yaml.safe_load((WK / "inputs" / "thresholds.yaml").read_text(encoding="utf-8"))
s = json.loads((WK / "results" / "logs" / "real_summary.json").read_text(encoding="utf-8"))
T0 = s["t0_ns"]


def load_rows():
    rows = []
    with open(WK / "results" / "logs" / "real_log.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            t = (int(r["stamp_ns"]) - T0) / 1e9
            if 36.7 <= t <= 46.0 and r["err_m"]:
                rows.append((round(t, 6), float(r["err_m"]), float(r["v_lin"]),
                             float(r["w_abs"]), float(r["pose_age_s"])))
    return rows


FIELDS = ["stamp_ns", "err_m", "v_lin", "w_abs", "pose_age_s", "timing_start_ns",
          "elapsed_s", "state", "reason", "confirmed", "confirm_ns"]


def run(tag, max_gap):
    cfg = dict(CFG)
    cfg["max_gap_s"] = max_gap
    tr = ArrivalTracker(**cfg)
    tr.dispatch("field_r1", "field_g1", "week5_stop_01", "p3_map", BASE_T, "offline_dispatch_week5")
    tr.on_success("field_r1", "field_g1", "p3_map", 3, BASE_T + int(36.70 * 1e9), "offline_manual_marker")
    out = WK / "results" / f"retest_{tag}"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for (t, err, v, w, age) in load_rows():
        if 41.0 <= t <= 41.5:
            continue  # the 0.5 s sampling gap
        rec = tr.step(BASE_T + int(round(t * 1e9)), err_m=err, v_lin=v, w_abs=w,
                      pose_age_s=age, px_map=0.0, py_map=0.0)
        rows.append(rec)
    with open(out / "gap_retest.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        wr.writeheader()
        wr.writerows(rows)
    summary = {
        "max_gap_s": max_gap, "confirmed": tr.confirmed,
        "confirm_rel_s": None if tr.confirm_ns is None else round((tr.confirm_ns - BASE_T) / 1e9, 6),
        "timing_start_rel_s": None if tr.timing_start_ns is None else round((tr.timing_start_ns - BASE_T) / 1e9, 6),
        "gap_removed_s": [41.0, 41.5],
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


before = run("before", 0.2)
after = run("after", 0.6)
with open(WK / "results" / "retest_summary.csv", "w", newline="", encoding="utf-8") as f:
    wr = csv.DictWriter(f, fieldnames=["stage", "max_gap_s", "confirmed", "timing_start_rel_s", "confirm_rel_s"], extrasaction="ignore")
    wr.writeheader()
    for tag, s2 in (("before", before), ("after", after)):
        wr.writerow({"stage": tag, **s2})
print("before", before)
print("after", after)

