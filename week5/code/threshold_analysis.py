#!/usr/bin/env python3
"""Threshold basis for Week 5, task 2: static noise, low-speed creep, sample
gaps and a motion/stop segment list from the field bag (derived CSVs)."""
import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
WK = HERE.parent
DATA = WK / "data"
OUT = WK / "results"
OUT.mkdir(parents=True, exist_ok=True)


def read(name):
    with open(DATA / name, encoding="utf-8") as f:
        return [dict(r) for r in csv.DictReader(f)]


odom = sorted(read("odom.csv"), key=lambda r: int(r["stamp_ns"]))
tf = read("tf.csv")
amcl = read("amcl_pose.csv")
imgs = sorted(read("images.csv"), key=lambda r: int(r["stamp_ns"]))
T0 = int(odom[0]["stamp_ns"])


def rel(t):
    return (int(t) - T0) / 1e9


series = []
for o in odom:
    series.append((rel(o["stamp_ns"]), math.hypot(float(o["vx"]), float(o["vy"])), abs(float(o["wz"]))))


def segments(pred, min_dur):
    out = []
    cur = None
    for t, v, w in series:
        ok = pred(v, w)
        if ok:
            cur = [t, t] if cur is None else [cur[0], t]
        elif cur is not None:
            if cur[1] - cur[0] >= min_dur:
                out.append(tuple(cur))
            cur = None
    if cur is not None and cur[1] - cur[0] >= min_dur:
        out.append(tuple(cur))
    return out


def stats(a, b, pred=None):
    seg = [(v, w) for t, v, w in series if a <= t <= b and (pred is None or pred(v, w))]
    if not seg:
        return None
    vs = sorted(x[0] for x in seg)
    ws = sorted(x[1] for x in seg)
    n = len(seg)
    return {
        "n": n, "v_max": round(vs[-1], 5), "v_p99": round(vs[int(n * 0.99) - 1 if n > 1 else 0], 5),
        "v_median": round(vs[n // 2], 5), "w_max": round(ws[-1], 5),
        "w_p99": round(ws[int(n * 0.99) - 1 if n > 1 else 0], 5),
    }


static_segs = segments(lambda v, w: v < 0.02 and w < 0.01, 0.5)
moving_segs = segments(lambda v, w: v > 0.05, 0.3)
creep_segs = segments(lambda v, w: 0.005 < v < 0.06, 0.3)

# static noise: skip the first 0.5 s of each stop (settling)
static_stats = []
for a, b in static_segs:
    s = stats(a + 0.5, b)
    if s:
        static_stats.append({"start_s": round(a, 3), "end_s": round(b, 3), "dur_s": round(b - a, 3), **s})

creep_stats = []
for a, b in creep_segs:
    s = stats(a, b)
    creep_stats.append({"start_s": round(a, 3), "end_s": round(b, 3), "dur_s": round(b - a, 3), **s})

# gaps
def dt_list(vals):
    d = sorted((b - a) / 1e9 for a, b in zip(vals, vals[1:]))
    return {"n": len(vals), "dt_min": round(d[0], 6), "dt_median": round(d[len(d) // 2], 6),
            "dt_max": round(d[-1], 6)}


odom_dt = dt_list([int(o["stamp_ns"]) for o in odom])
mo = sorted(int(t["stamp_ns"]) for t in tf if t["parent"] == "map" and t["child"] == "odom")
map_odom_dt = dt_list(mo)
img_dt = dt_list([int(i["stamp_ns"]) for i in imgs])

result = {
    "t0_ns": T0,
    "frames": {
        "odom": {"frame_id": odom[0]["frame_id"], "child_frame_id": odom[0]["child_frame_id"],
                 "linear_unit": "m/s", "angular_unit": "rad/s"},
        "amcl_pose": {"frame_id": amcl[0]["frame_id"] if amcl else None, "n": len(amcl),
                      "span_s": [round(rel(amcl[0]["stamp_ns"]), 3), round(rel(amcl[-1]["stamp_ns"]), 3)] if amcl else None},
        "map_odom_tf": {"parent": "map", "child": "odom", "n": len(mo),
                        "span_s": [round(rel(mo[0]), 3), round(rel(mo[-1]), 3)]},
        "images": {"frame_id": imgs[0]["frame_id"], "width": int(imgs[0]["width"]),
                   "height": int(imgs[0]["height"]), "encoding": imgs[0]["encoding"],
                   "n": len(imgs), "span_s": [round(rel(imgs[0]["stamp_ns"]), 3), round(rel(imgs[-1]["stamp_ns"]), 3)]},
    },
    "ranges_s": {
        "odom": [round(rel(odom[0]["stamp_ns"]), 3), round(rel(odom[-1]["stamp_ns"]), 3)],
        "images": [round(rel(imgs[0]["stamp_ns"]), 3), round(rel(imgs[-1]["stamp_ns"]), 3)],
    },
    "gaps": {"odom": odom_dt, "map_odom_tf": map_odom_dt, "images": img_dt},
    "static_segments": static_stats,
    "moving_segments": [[round(a, 3), round(b, 3)] for a, b in moving_segs],
    "creep_segments": creep_stats,
    "chosen": {
        "pos_tol": 0.35, "v_lin_max": 0.03, "w_max": 0.02,
        "confirm_s": 2.0, "max_gap_s": 0.2, "pose_max_age_s": 0.5,
    },
    "basis": {
        "v_lin_max": "static inner max is 0.017 m/s (first stop 0.008, last stop 0.000); 0.03 is ~1.8x the largest static noise and below the observed creep/approach speeds (0.046-0.085 m/s)",
        "w_max": "static inner max |wz| is 0.0049 rad/s; 0.02 is 4x, while turning/creep shows 0.05-0.38 rad/s",
        "confirm_s": "task requires 2.0 s continuous; message time differences are used",
        "max_gap_s": "odom dt is 6.9-14.1 ms and map->odom dt is 98-101 ms; 0.2 s accepts one lost 10 Hz localization step and rejects the 0.5 s test gap",
        "pose_max_age_s": "map->odom arrives every ~0.1 s; 0.5 s is 5 steps, still far below the 20 s stop",
    },
}
(OUT / "threshold_basis.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

with open(OUT / "timeline_segments.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["kind", "start_s", "end_s", "dur_s"])
    for name, segs in (("static", static_segs), ("moving", moving_segs), ("creep", creep_segs)):
        for a, b in segs:
            w.writerow([name, round(a, 3), round(b, 3), round(b - a, 3)])

print("static:", [(round(a, 2), round(b, 2)) for a, b in static_segs])
print("moving:", [(round(a, 2), round(b, 2)) for a, b in moving_segs])
print("creep:", [(round(a, 2), round(b, 2)) for a, b in creep_segs])
print("odom dt:", odom_dt)
print("map->odom dt:", map_odom_dt)
print("image dt:", img_dt)
print("images span:", result["ranges_s"]["images"], "amcl:", result["frames"]["amcl_pose"]["span_s"])
