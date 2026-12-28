#!/usr/bin/env python3
import json
import math
import sys
import yaml
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


def norm_deg(a):
    return (a + 180.0) % 360.0 - 180.0


site_path, wp_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
site = yaml.safe_load(open(site_path, encoding="utf-8"))
wp = yaml.safe_load(open(wp_path, encoding="utf-8"))
p = wp["points"][0]
dev = site["device"]
b = site["bounds"]

# 期望方向：设备坐标 - 停车点坐标
dx = dev["x"] - p["x"]
dy = dev["y"] - p["y"]
yaw_expect = math.degrees(math.atan2(dy, dx))

theta = math.radians(p["yaw"])
goal = {
    "name": p["name"],
    "frame_id": wp["frame"],
    "position": {"x": p["x"], "y": p["y"], "z": 0.0},
    "orientation": {
        "x": 0.0,
        "y": 0.0,
        "z": math.sin(theta / 2.0),
        "w": math.cos(theta / 2.0),
    },
}
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(goal, f, indent=2, ensure_ascii=False)

# 读回
g = json.load(open(out_path, encoding="utf-8"))
z, w = g["orientation"]["z"], g["orientation"]["w"]
yaw_back = math.degrees(2.0 * math.atan2(z, w))
diff = norm_deg(yaw_back - yaw_expect)
print(f"expected yaw = {yaw_expect:.2f} deg")
print(f"file yaw     = {p['yaw']:.2f} deg")
print(f"readback yaw = {yaw_back:.2f} deg")
print(f"angle diff   = {diff:.2f} deg")
if abs(diff) > 1.0:
    print("WARNING: 朝向与设备方向不一致！")

# 对照图
p0 = (p["x"], p["y"])
d = (dev["x"], dev["y"])
fig, ax = plt.subplots(figsize=(8, 6))
ax.add_patch(Rectangle((b["xmin"], b["ymin"]), b["xmax"] - b["xmin"],
                       b["ymax"] - b["ymin"], fill=False, edgecolor="black", lw=2))
ax.plot(*p0, "ro", label="parking")
ax.plot(*d, "bs", label="device")
ax.annotate("", xy=d, xytext=p0, arrowprops=dict(arrowstyle="->", color="black", lw=2))
L = 3.0
ax.annotate("", xy=(p0[0] + L * math.cos(math.radians(yaw_back)),
                    p0[1] + L * math.sin(math.radians(yaw_back))),
            xytext=p0, arrowprops=dict(arrowstyle="->", color="red", lw=2))
ax.set_xlim(0, 11); ax.set_ylim(0, 9); ax.set_aspect("equal")
ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)")
ax.set_title(f"heading check: diff = {diff:.2f} deg")
ax.grid(True, ls="--", alpha=0.5); ax.legend()
fig.savefig(out_path.replace(".json", "_compare.png"), dpi=150, bbox_inches="tight")