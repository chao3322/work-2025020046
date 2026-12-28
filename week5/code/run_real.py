#!/usr/bin/env python3
"""Replay the real manual-drive bag stream (derived CSVs) through the Week 5
arrival/stop state machine and write the evidence logs.

Inputs (relative to the Week5 folder):
  data/odom.csv, data/tf.csv        extracted from week5_stop.bag
  inputs/field/p3_map.yaml          field single point (p3_map / week5_stop_01)
  inputs/thresholds.yaml            thresholds
Outputs:
  results/logs/real_log.csv
  results/logs/real_events.csv
  results/logs/real_summary.json
  results/logs/real_confirm_pair.csv
"""
import bisect
import csv
import json
import math
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
WK = HERE.parent
DATA = WK / "data"
OUT = WK / "results" / "logs"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(HERE))
from week5_core import ArrivalTracker, quat_rotate  # noqa: E402

# ----- inputs ---------------------------------------------------------------
cfg = yaml.safe_load((WK / "inputs" / "thresholds.yaml").read_text(encoding="utf-8"))
field = yaml.safe_load((WK / "inputs" / "field" / "p3_map.yaml").read_text(encoding="utf-8"))
goal = field["points"][0]
MAP_ID = field["map_id"]
GOAL_NAME = goal["name"]
GOAL_X, GOAL_Y = float(goal["x"]), float(goal["y"])

with open(DATA / "odom.csv", encoding="utf-8") as f:
    odom = [dict(r) for r in csv.DictReader(f)]
with open(DATA / "tf.csv", encoding="utf-8") as f:
    tfs = [dict(r) for r in csv.DictReader(f)]

map_odom = sorted(
    [(int(r["stamp_ns"]), float(r["tx"]), float(r["ty"]), float(r["tz"]),
      float(r["qx"]), float(r["qy"]), float(r["qz"]), float(r["qw"]))
     for r in tfs if r["parent"] == "map" and r["child"] == "odom"],
    key=lambda x: x[0],
)
odom.sort(key=lambda r: int(r["stamp_ns"]))
mo_times = [x[0] for x in map_odom]
T0 = int(odom[0]["stamp_ns"])

# Offline success marker: the first pose inside 0.35 m is at 36.69 s and the
# vehicle comes to rest after 40.09 s.  The bag is a manual-drive bag, so this
# marker is an offline annotation, not an actionlib result.
SUCCESS_REL_S = 36.70
SUCCESS_NS = T0 + int(SUCCESS_REL_S * 1e9)
DISPATCH_NS = T0
RUN_ID = "field_r1"
GOAL_ID = "field_g1"

tracker = ArrivalTracker(**cfg)

events = []
ev = tracker.dispatch(RUN_ID, GOAL_ID, GOAL_NAME, MAP_ID, DISPATCH_NS,
                      source="offline_dispatch_week5")
ev["basis"] = "offline dispatch of the field single-point goal"
events.append(ev)

success_ev = {
    "kind": "success", "run_id": RUN_ID, "goal_id": GOAL_ID, "point": GOAL_NAME,
    "map_id": MAP_ID, "t_ns": SUCCESS_NS, "source": "offline_manual_marker",
    "status": 3, "accepted": "", "reason": "not_applied",
    "basis": ("manual driving; first map pose within 0.35 m at 36.69 s, vehicle "
              "comes to rest at 40.09 s; hand-annotated offline success, not a "
              "real actionlib result"),
}
events.append(success_ev)
success_applied = False

records = []
for row in odom:
    t = int(row["stamp_ns"])
    if (not success_applied) and t >= SUCCESS_NS:
        res = tracker.on_success(RUN_ID, GOAL_ID, MAP_ID, 3, SUCCESS_NS,
                              source="offline_manual_marker")
        success_ev["accepted"] = res["accepted"]
        success_ev["reason"] = res["reason"]
        success_applied = True

    idx = bisect.bisect_right(mo_times, t) - 1
    err = age = None
    px_map = py_map = None
    tf_stamp = None
    if idx >= 0:
        mt, mx, my, mz, mqx, mqy, mqz, mqw = map_odom[idx]
        tf_stamp = mt
        age = (t - mt) / 1e9
        oq = (float(row["qx"]), float(row["qy"]), float(row["qz"]), float(row["qw"]))
        op = (float(row["px"]), float(row["py"]), 0.0)
        rot = quat_rotate((mqx, mqy, mqz, mqw), op)
        px_map, py_map = mx + rot[0], my + rot[1]
        err = math.hypot(px_map - GOAL_X, py_map - GOAL_Y)
    v = math.hypot(float(row["vx"]), float(row["vy"]))
    w = abs(float(row["wz"]))
    rec = tracker.step(t, err_m=err, v_lin=v, w_abs=w, pose_age_s=age,
                       px_map=px_map, py_map=py_map)
    rec["tf_stamp_ns"] = tf_stamp
    rec["input_source"] = "week5_stop.bag/odom"
    rec["goal_x"] = GOAL_X
    rec["goal_y"] = GOAL_Y
    records.append(rec)

# ----- write logs -----------------------------------------------------------
fields = ["run_id", "goal_id", "point", "map_id", "input_source", "event_source",
          "stamp_ns", "dispatch_ns", "success_ns", "tf_stamp_ns", "px_map", "py_map",
          "goal_x", "goal_y", "err_m", "v_lin", "w_abs", "pose_age_s",
          "timing_start_ns", "elapsed_s", "state", "reason", "confirmed", "confirm_ns"]
with open(OUT / "real_log.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
    w.writeheader()
    for r in records:
        w.writerow(r)

ev_fields = ["kind", "run_id", "goal_id", "point", "map_id", "t_ns", "source",
             "status", "accepted", "reason", "basis"]
with open(OUT / "real_events.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=ev_fields, extrasaction="ignore")
    w.writeheader()
    for e in events:
        w.writerow(e)

conf_idx = next((i for i, r in enumerate(records) if r["confirmed"]), None)
summary = {
    "thresholds": cfg,
    "goal": {"name": GOAL_NAME, "x": GOAL_X, "y": GOAL_Y, "map_id": MAP_ID},
    "dispatch_ns": DISPATCH_NS,
    "success_ns": SUCCESS_NS,
    "success_rel_s": SUCCESS_REL_S,
    "success_source": "offline_manual_marker",
    "t0_ns": T0,
    "confirmed": tracker.confirmed,
    "confirm_ns": tracker.confirm_ns,
    "confirm_rel_s": None if tracker.confirm_ns is None else round((tracker.confirm_ns - T0) / 1e9, 6),
    "timing_start_ns": tracker.timing_start_ns,
    "timing_start_rel_s": None if tracker.timing_start_ns is None else round((tracker.timing_start_ns - T0) / 1e9, 6),
    "data": {
        "odom_messages": len(odom),
        "map_odom_tf_messages": len(map_odom),
        "odom_start_ns": int(odom[0]["stamp_ns"]),
        "odom_end_ns": int(odom[-1]["stamp_ns"]),
    },
}
with open(OUT / "real_summary.json", "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)

if conf_idx is not None:
    pair = records[max(0, conf_idx - 1): conf_idx + 1]
    with open(OUT / "real_confirm_pair.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in pair:
            w.writerow(r)
    for i, r in enumerate(pair):
        print("pair", "prev" if i == 0 else "cur",
              "t_rel=%.4f" % ((r["stamp_ns"] - T0) / 1e9),
              "err=%.3f" % r["err_m"], "v=%.4f" % r["v_lin"], "w=%.4f" % r["w_abs"],
              "start_rel=%.4f" % ((r["timing_start_ns"] - T0) / 1e9),
              "elapsed=%.4f" % r["elapsed_s"], r["state"], r["reason"], r["confirmed"])
else:
    print("NOT CONFIRMED")

print("confirmed:", tracker.confirmed,
      "confirm_rel_s:", None if tracker.confirm_ns is None else round((tracker.confirm_ns - T0) / 1e9, 4))
print("records:", len(records))


field_check = {
    "map_id": MAP_ID, "map_id_expected": "p3_map", "map_id_ok": MAP_ID == "p3_map",
    "frame": field.get("frame"), "frame_ok": field.get("frame") == "map",
    "name": GOAL_NAME, "name_expected": "week5_stop_01", "name_ok": GOAL_NAME == "week5_stop_01",
    "x_ok": abs(GOAL_X - (-5.322054696)) < 1e-9,
    "y_ok": abs(GOAL_Y - 12.450762265) < 1e-9,
    "yaw": float(goal.get("yaw", 0.0)),
    "yaw_expected": 89.353505,
    "yaw_ok": abs(float(goal.get("yaw", 0.0)) - 89.353505) < 1e-6,
}
with open(OUT / "field_check.json", "w", encoding="utf-8") as f:
    json.dump(field_check, f, ensure_ascii=False, indent=2)
