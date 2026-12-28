#!/usr/bin/env python3
"""Figures for the Week 5 report: distance/speed timeline and the map trajectory."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
WK = HERE.parent
LOGS = WK / "results" / "logs"
PLOTS = WK / "results" / "plots"
PLOTS.mkdir(parents=True, exist_ok=True)

s = json.loads((LOGS / "real_summary.json").read_text(encoding="utf-8"))
t0 = s["t0_ns"]
rows = list(csv.DictReader(open(LOGS / "real_log.csv", encoding="utf-8")))

ts, errs, vs, ws, xs, ys = [], [], [], [], [], []
for r in rows:
    t = (int(r["stamp_ns"]) - t0) / 1e9
    ts.append(t)
    errs.append(float(r["err_m"]) if r["err_m"] else float("nan"))
    vs.append(float(r["v_lin"]) if r["v_lin"] else float("nan"))
    ws.append(float(r["w_abs"]) if r["w_abs"] else float("nan"))
    if r["px_map"]:
        xs.append(float(r["px_map"]))
        ys.append(float(r["py_map"]))

ev = s["success_rel_s"]
tstart = s["timing_start_rel_s"]
tconf = s["confirm_rel_s"]

fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
ax = axes[0]
ax.plot(ts, errs, lw=0.8, color="#1f77b4")
ax.axhline(0.35, color="red", ls="--", lw=1, label="position tolerance 0.35 m")
ax.axvline(ev, color="green", ls=":", lw=1.2, label=f"offline success marker {ev:.2f} s")
ax.axvline(tconf, color="orange", ls="-.", lw=1.2, label=f"confirmed {tconf:.2f} s")
ax.set_ylabel("planar error (m)")
ax.set_ylim(0, 4.6)
ax.legend(loc="upper right", fontsize=8)
ax.grid(alpha=0.3)
ax.set_title("week5_stop.bag: distance to goal and planar speed")

ax = axes[1]
ax.plot(ts, vs, lw=0.8, label="v = hypot(vx, vy) (m/s)")
ax.plot(ts, ws, lw=0.8, label="|wz| (rad/s)")
ax.axhline(0.03, color="#1f77b4", ls="--", lw=1, label="v threshold 0.03 m/s")
ax.axhline(0.02, color="#ff7f0e", ls="--", lw=1, label="w threshold 0.02 rad/s")
ax.axvline(ev, color="green", ls=":", lw=1.2)
ax.axvline(tconf, color="orange", ls="-.", lw=1.2)
ax.set_xlabel("time since first odom stamp (s)")
ax.set_ylabel("speed")
ax.legend(loc="upper right", fontsize=8)
ax.grid(alpha=0.3)

fig.tight_layout()
fig.savefig(PLOTS / "timeline.png", dpi=150)
print("saved", PLOTS / "timeline.png")

fig, ax = plt.subplots(figsize=(7, 7))
ax.plot(xs, ys, lw=0.9, color="#1f77b4", label="map trajectory")
ax.plot(xs[0], ys[0], "go", label="start")
ax.plot([s["goal"]["x"]], [s["goal"]["y"]], "r*", ms=14, label="goal week5_stop_01")
# stop interval from timing start to confirmation
stop_idx = [i for i, t in enumerate(ts) if tstart is not None and tstart - 0.05 <= t <= tconf + 0.05]
ax.plot([xs[i] for i in stop_idx], [ys[i] for i in stop_idx], "r.", ms=3, label="stop timer window")
ax.set_aspect("equal")
ax.set_xlabel("map x (m)")
ax.set_ylabel("map y (m)")
ax.legend(fontsize=8)
ax.grid(alpha=0.3)
ax.set_title("week5_stop.bag: map trajectory")
fig.tight_layout()
fig.savefig(PLOTS / "trajectory.png", dpi=150)
print("saved", PLOTS / "trajectory.png")
