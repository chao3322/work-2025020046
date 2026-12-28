#!/usr/bin/env python3
"""Week 5 synthetic / modified copies and the A/B/C three-point scenario.

Every scenario runs the same ArrivalTracker used by the real replay.  Logs go
to results/scenarios/<name>.csv and a one-line expectation/actual summary goes
to results/scenarios/scenario_results.csv.

Two groups are kept apart:
  * task1_* : three-point config, A-late / B-short / C-normal, old run, other
              goal, not-success, position boundary (synthetic),
  * task3_* : modified copies of the real week5_stop stream (normal, position
              out of tolerance, speed interruption, gap, far-apart records,
              duplicate/reverse time, old goal success, after-confirm messages,
              slow creep vs stop).
"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WK = HERE.parent
OUT = WK / "results" / "scenarios"
OUT.mkdir(parents=True, exist_ok=True)
LOG = WK / "results" / "logs"
sys.path.insert(0, str(HERE))
from week5_core import ArrivalTracker  # noqa: E402

import yaml  # noqa: E402

CFG = yaml.safe_load((WK / "inputs" / "thresholds.yaml").read_text(encoding="utf-8"))
BASE_T = 1_000_000_000_000

LOG_FIELDS = ["run_id", "goal_id", "point", "map_id", "stamp_ns", "px_map", "py_map",
              "err_m", "v_lin", "w_abs", "pose_age_s", "dispatch_ns", "success_ns",
              "timing_start_ns", "elapsed_s", "state", "reason", "confirmed", "confirm_ns"]


def ns(rel):
    return BASE_T + int(round(rel * 1e9))


class Sim:
    def __init__(self, **cfg):
        self.tr = ArrivalTracker(**cfg)
        self.log = []
        self.events = []
        self.confirm_count = 0

    def dispatch(self, run_id, goal_id, point, map_id, rel, source="synth_dispatch"):
        ev = self.tr.dispatch(run_id, goal_id, point, map_id, ns(rel), source)
        self.events.append(ev)

    def success(self, run_id, goal_id, map_id, status, rel, source="synth_success"):
        ev = self.tr.on_success(run_id, goal_id, map_id, status, ns(rel), source)
        self.events.append(ev)
        return ev

    def sample(self, rel, err=0.0, v=0.0, w=0.0, age=0.05, px=0.0, py=0.0):
        rec = self.tr.step(ns(rel), err_m=err, v_lin=v, w_abs=w, pose_age_s=age,
                           px_map=px, py_map=py)
        self.log.append(rec)
        if rec["confirmed"] and rec["reason"] == "confirmed":
            self.confirm_count += 1
        return rec

    def stop_run(self, start, end, step=0.1, err=0.05, v=0.0, w=0.0, age=0.05):
        t = start
        while t <= end + 1e-9:
            self.sample(round(t, 3), err=err, v=v, w=w, age=age)
            t += step

    def write(self, name):
        with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=LOG_FIELDS, extrasaction="ignore")
            w.writeheader()
            w.writerows(self.log)
        with open(OUT / f"{name}_events.csv", "w", newline="", encoding="utf-8") as f:
            keys = ["kind", "run_id", "goal_id", "point", "map_id", "t_ns", "source",
                    "accepted", "reason"]
            w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
            w.writeheader()
            for e in self.events:
                w.writerow(e)

    def rel(self, t_ns):
        return round((int(t_ns) - BASE_T) / 1e9, 6) if t_ns else None


def load_real():
    s = json.loads((LOG / "real_summary.json").read_text(encoding="utf-8"))
    t0 = s["t0_ns"]
    rows = []
    with open(LOG / "real_log.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append((round((int(r["stamp_ns"]) - t0) / 1e9, 6),
                         float(r["err_m"]) if r["err_m"] else None,
                         float(r["v_lin"]) if r["v_lin"] else None,
                         float(r["w_abs"]) if r["w_abs"] else None,
                         float(r["pose_age_s"]) if r["pose_age_s"] else None))
    return rows, s


def real_based(name, t_start, t_end, modify=None):
    rows, s = load_real()
    sim = Sim(**CFG)
    sim.dispatch("field_r1", "field_g1", "week5_stop_01", "p3_map", 0.0, "offline_dispatch_week5")
    sim.success("field_r1", "field_g1", "p3_map", 3, 36.70, "offline_manual_marker")
    for (t, err, v, w, age) in rows:
        if t < t_start or t > t_end:
            continue
        if err is None or v is None or w is None or age is None:
            continue
        if modify:
            t, err, v, w, age = modify(t, err, v, w, age)
            if t is None:
                continue
        sim.sample(t, err=err, v=v, w=w, age=age)
    sim.write(name)
    return sim, s


def summarize(results, name, mod, expected, sim, note=""):
    confs = [r for r in sim.log if r["confirmed"] and r["reason"] == "confirmed"]
    actual = "confirmed once at t=%.3f" % confs[0]["elapsed_s"] if False else None
    results.append({
        "scenario": name,
        "change": mod,
        "expected": expected,
        "confirm_count": sim.confirm_count,
        "confirm_rel_s": sim.rel(sim.tr.confirm_ns),
        "actual": "CONFIRMED" if sim.tr.confirmed else "not confirmed",
        "note": note,
    })


results = []

# ---------------------------------------------------------------- task 1 ----
# A-late result, B not yet 2 s, C normal stop.
s = Sim(**CFG)
s.dispatch("r1", "gA", "wp1", "site_a", 0.0)
s.success("r1", "gA", "site_a", 3, 1.0)
s.dispatch("r1", "gB", "wp2", "site_a", 2.0)   # switch clears A success/timing/lock
ev_late = s.success("r1", "gA", "site_a", 3, 3.0)  # late A result after switch
s.success("r1", "gB", "site_a", 3, 4.0)
s.stop_run(4.1, 5.5)                        # B only 1.4 s
s.sample(5.8, v=0.10)                        # B moves again -> reset
s.dispatch("r1", "gC", "wp3", "site_a", 6.0)
s.success("r1", "gC", "site_a", 3, 6.1)
s.stop_run(6.2, 8.5, err=0.10)               # C stops >= 2 s
s.write("task1_abc")
summarize(results, "task1_abc", "A success at 1 s, switch to B at 2 s, late A at 3 s, B 1.4 s stop, switch to C at 6 s, C stop 6.2-8.5 s",
          "late A ignored; B not confirmed; C confirmed once", s,
          "late A result accepted=%s reason=%s" % (ev_late["accepted"], ev_late["reason"]))

# old run / other goal / not-success / no-success
s = Sim(**CFG)
s.dispatch("r2", "g1", "wp1", "site_a", 0.0)
e1 = s.success("r0", "g1", "site_a", 3, 0.5)     # old run
e2 = s.success("r2", "g9", "site_a", 3, 0.6)     # other goal
e3 = s.success("r2", "g1", "site_a", 2, 0.7)     # not success
s.stop_run(1.0, 3.5)
s.write("task1_bad_events")
summarize(results, "task1_bad_events", "success events: old run id, other goal id, status=2",
          "all rejected; no confirmation", s,
          "reasons=%s" % [e1["reason"], e2["reason"], e3["reason"]])

s = Sim(**CFG)
s.dispatch("r3", "g1", "wp1", "site_a", 0.0)
s.stop_run(0.2, 3.0)
s.write("task1_no_success")
summarize(results, "task1_no_success", "no success event", "no confirmation (success_missing)", s)

# position boundary 0.35 exactly vs slightly over
for err_val, name in ((0.35, "task1_boundary_exact"), (0.3501, "task1_boundary_over")):
    s = Sim(**CFG)
    s.dispatch("r4", "g1", "wp1", "site_a", 0.0)
    s.success("r4", "g1", "site_a", 3, 0.1)
    s.stop_run(0.2, 2.4, err=err_val)
    s.write(name)
    summarize(results, name, "position error %.4f m" % err_val,
              "confirmed" if err_val <= 0.35 else "not confirmed", s)

# ---------------------------------------------------------------- task 3 ----
# normal copy of the real stream 36.7-50 s
s, _ = real_based("task3_normal", 36.7, 50.0)
summarize(results, "task3_normal", "unchanged real stream 36.7-50 s",
          "confirmed once (same as real run)", s)

# normal copy extended to the end (messages after confirmation)
s, _ = real_based("task3_after_confirm", 36.7, 80.4)
summarize(results, "task3_after_confirm", "unchanged real stream 36.7-80.4 s",
          "still exactly one confirmation after later messages/restart", s)

# position out of tolerance: shift map x by +0.40 m from 36.7 s on
s, _ = real_based("task3_position_out", 36.7, 50.0, modify=lambda t, e, v, w, a: (t, e + 0.40, v, w, a))
summarize(results, "task3_position_out", "add +0.40 m to planar error in every sample",
          "not confirmed (out_of_tolerance)", s)

# speed interruption: one record at ~41.0 s has v=0.10
s, _ = real_based("task3_speed_interrupt", 36.7, 46.0,
                  modify=lambda t, e, v, w, a: (t, e, 0.10, w, a) if 40.95 <= t <= 41.05 else (t, e, v, w, a))
summarize(results, "task3_speed_interrupt", "record at 40.95-41.05 s changed to v=0.10",
          "timing reset; confirmation must re-accumulate 2 s", s)

# sampling gap: drop records 41.0-41.5 s
s, _ = real_based("task3_gap", 36.7, 46.0,
                  modify=lambda t, e, v, w, a: (None, e, v, w, a) if 41.0 <= t <= 41.5 else (t, e, v, w, a))
summarize(results, "task3_gap", "remove samples between 41.0 and 41.5 s (gap 0.5 s)",
          "timing reset at gap; confirmation re-accumulates 2 s", s)

# only two far-apart low-speed records
s = Sim(**CFG)
s.dispatch("r5", "g1", "wp1", "site_a", 0.0)
s.success("r5", "g1", "site_a", 3, 0.1)
s.sample(1.0, err=0.05, v=0.0, w=0.0)
s.sample(4.0, err=0.05, v=0.0, w=0.0)
s.write("task3_two_far_records")
summarize(results, "task3_two_far_records", "only two stopped samples at 1.0 s and 4.0 s",
          "no confirmation (gap > 0.2 s)", s)

# duplicate timestamp: duplicate a real record at 41.0 s
def dup(t, e, v, w, a):
    return (t, e, v, w, a)
s, _ = real_based("task3_duplicate", 36.7, 46.0)
# inject an exact duplicate of the record nearest 41.0 s
log_rows = list(s.log)
dup_rec = min(log_rows, key=lambda r: abs((int(r["stamp_ns"]) - BASE_T) / 1e9 - 41.0))
s.tr2 = None
# Simulate duplicate by re-feeding the same timestamp to a fresh tracker with the same stream
s2 = Sim(**CFG)
s2.dispatch("field_r1", "field_g1", "week5_stop_01", "p3_map", 0.0, "offline_dispatch_week5")
s2.success("field_r1", "field_g1", "p3_map", 3, 36.70, "offline_manual_marker")
for r in s.log:
    t = (int(r["stamp_ns"]) - BASE_T) / 1e9
    s2.sample(t, err=r["err_m"], v=r["v_lin"], w=r["w_abs"], age=r["pose_age_s"])
    if abs(t - 41.0) < 0.006:
        s2.sample(t, err=r["err_m"], v=r["v_lin"], w=r["w_abs"], age=r["pose_age_s"])  # duplicate
s2.write("task3_duplicate")
summarize(results, "task3_duplicate", "duplicate the sample nearest 41.0 s",
          "duplicate timestamp rejected; timing restarts; still one confirmation", s2)

# reverse timestamp: re-feed the sample at 41.0 s with time 40.5 s after 41.0 s
s3 = Sim(**CFG)
s3.dispatch("field_r1", "field_g1", "week5_stop_01", "p3_map", 0.0, "offline_dispatch_week5")
s3.success("field_r1", "field_g1", "p3_map", 3, 36.70, "offline_manual_marker")
for r in s.log:
    t = (int(r["stamp_ns"]) - BASE_T) / 1e9
    s3.sample(t, err=r["err_m"], v=r["v_lin"], w=r["w_abs"], age=r["pose_age_s"])
    if abs(t - 41.0) < 0.006:
        s3.sample(40.5, err=r["err_m"], v=r["v_lin"], w=r["w_abs"], age=r["pose_age_s"])  # reverse
s3.write("task3_reverse")
summarize(results, "task3_reverse", "after 41.0 s re-feed a record with time 40.5 s",
          "reverse time rejected; timing restarts; still one confirmation", s3)

# old goal success after confirmation
s4, _ = real_based("task3_old_goal_after_confirm", 36.7, 50.0)
ev_old = s4.success("r_old", "g_old", "p3_map", 3, 45.0)
s4.write("task3_old_goal_after_confirm")
summarize(results, "task3_old_goal_after_confirm", "inject success event for old run/goal at 45 s",
          "ignored; still exactly one confirmation", s4, "reason=%s" % ev_old["reason"])

# slow creep vs true stop (synthetic)
s = Sim(**CFG)
s.dispatch("r6", "g1", "wp1", "site_a", 0.0)
s.success("r6", "g1", "site_a", 3, 0.1)
s.stop_run(0.2, 3.0, err=0.05, v=0.05, w=0.0)   # creep above threshold
s.stop_run(3.1, 5.3, err=0.05, v=0.0, w=0.0)    # true stop
s.write("task3_creep_vs_stop")
summarize(results, "task3_creep_vs_stop", "creep v=0.05 m/s for 2.8 s, then stop at 3.1 s",
          "no confirmation during creep; confirmed 2 s after stop starts", s)

with open(OUT / "scenario_results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["scenario", "change", "expected", "actual",
                                      "confirm_count", "confirm_rel_s", "note"])
    w.writeheader()
    for r in results:
        w.writerow(r)

for r in results:
    print(f"{r['scenario']:32s} count={r['confirm_count']} {r['actual']:12s} rel={r['confirm_rel_s']}")

print("scenarios:", len(results))

