#!/usr/bin/env python3
import math
import os
import yaml
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

map_id = "site_a"
bounds = {"xmin": 0.0, "xmax": 10.0, "ymin": 0.0, "ymax": 8.0}
park = (3.0, 3.0)
device = (7.5, 5.5)

dx = device[0] - park[0]
dy = device[1] - park[1]
yaw = math.degrees(math.atan2(dy, dx))

os.makedirs(map_id, exist_ok=True)

site = {"map_id": map_id, "bounds": bounds,
        "device": {"x": device[0], "y": device[1]}}
wp = {"frame": "map",
      "points": [{"name": "wp1", "x": park[0], "y": park[1], "yaw": round(yaw, 2)}]}

with open(f"{map_id}/site.yaml", "w", encoding="utf-8") as f:
    yaml.safe_dump(site, f, sort_keys=False, allow_unicode=True)
with open(f"{map_id}/waypoints.yaml", "w", encoding="utf-8") as f:
    yaml.safe_dump(wp, f, sort_keys=False, allow_unicode=True)

fig, ax = plt.subplots(figsize=(8, 6))
ax.add_patch(Rectangle((bounds["xmin"], bounds["ymin"]),
                       bounds["xmax"] - bounds["xmin"],
                       bounds["ymax"] - bounds["ymin"],
                       fill=False, edgecolor="black", lw=2))
ax.plot(*park, "ro", label=f"parking ({park[0]}, {park[1]})")
ax.plot(*device, "bs", label=f"device ({device[0]}, {device[1]})")
ax.annotate("", xy=device, xytext=park,
            arrowprops=dict(arrowstyle="->", color="red", lw=2))
ax.annotate(f"yaw = {yaw:.2f} deg", xy=((park[0] + device[0]) / 2,
            (park[1] + device[1]) / 2), xytext=(0, 8),
            textcoords="offset points", color="red")
ax.set_xlim(0, 11); ax.set_ylim(0, 9)
ax.set_aspect("equal")
ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)")
ax.set_title(f"Top view of {map_id} (unit: m)")
ax.grid(True, ls="--", alpha=0.5)
ax.legend()
fig.savefig(f"{map_id}/map_topview.png", dpi=150, bbox_inches="tight")
print("dx =", dx, " dy =", dy, " yaw =", yaw)