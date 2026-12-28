#!/usr/bin/env python3
"""Validate a waypoint file against a site file (Week 5, task 1).

Checks: map id, frame, single/multiple points, unique names, finite numbers,
yaw range, closed-interval bounds, and that the list order is preserved.
"""
import argparse
import json
import math
import sys

import yaml


def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def validate(site_path, wp_path, expected_map=None):
    errors = []
    site = load_yaml(site_path)
    wp = load_yaml(wp_path)

    if not isinstance(site, dict):
        errors.append("site: top level must be a mapping")
        site = {}
    map_id = site.get("map_id")
    if not isinstance(map_id, str) or not map_id.strip():
        errors.append("site: map_id must be a non-empty string")
    elif expected_map and map_id != expected_map:
        errors.append(f"site: map_id {map_id!r} != expected {expected_map!r}")

    bounds = site.get("bounds")
    if not isinstance(bounds, dict):
        errors.append("site: bounds must be a mapping")
        bounds = {}
    for k in ("xmin", "xmax", "ymin", "ymax"):
        if k not in bounds or not is_num(bounds[k]):
            errors.append(f"site.bounds.{k}: missing or not finite")
    if all(is_num(bounds.get(k)) for k in ("xmin", "xmax", "ymin", "ymax")):
        if bounds["xmin"] >= bounds["xmax"]:
            errors.append("site.bounds: xmin must be < xmax")
        if bounds["ymin"] >= bounds["ymax"]:
            errors.append("site.bounds: ymin must be < ymax")

    if not isinstance(wp, dict):
        errors.append("waypoints: top level must be a mapping")
        wp = {}
    if wp.get("frame") != "map":
        errors.append(f"waypoints: frame must be 'map', got {wp.get('frame')!r}")

    points = wp.get("points")
    if not isinstance(points, list) or not points:
        errors.append("waypoints: points must be a non-empty list")
        points = []

    names = []
    for i, p in enumerate(points):
        tag = f"points[{i}]"
        if not isinstance(p, dict):
            errors.append(f"{tag}: must be a mapping")
            continue
        name = p.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append(f"{tag}: name must be a non-empty string")
        else:
            if name in names:
                errors.append(f"{tag}: duplicate name {name!r}")
            names.append(name)
        for k in ("x", "y", "yaw"):
            if k not in p:
                errors.append(f"{tag}: missing {k}")
            elif not is_num(p[k]):
                errors.append(f"{tag}.{k}: not a finite number")
        if is_num(p.get("yaw")) and not (-180.0 <= float(p["yaw"]) <= 180.0):
            errors.append(f"{tag}.yaw: {p['yaw']} outside [-180, 180]")
        if (all(is_num(bounds.get(k)) for k in ("xmin", "xmax", "ymin", "ymax"))
                and is_num(p.get("x")) and is_num(p.get("y"))):
            if not (bounds["xmin"] <= p["x"] <= bounds["xmax"] and bounds["ymin"] <= p["y"] <= bounds["ymax"]):
                errors.append(f"{tag}: ({p['x']}, {p['y']}) outside bounds")
    return errors, points, site


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("site")
    ap.add_argument("waypoints")
    ap.add_argument("--expect-map")
    ap.add_argument("--json-out")
    args = ap.parse_args()
    errors, points, site = validate(args.site, args.waypoints, args.expect_map)
    result = {
        "site": args.site, "waypoints": args.waypoints,
        "map_id": site.get("map_id"), "frame": "map",
        "count": len(points), "order": [p.get("name") for p in points if isinstance(p, dict)],
        "errors": errors, "pass": not errors,
    }
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    if errors:
        print("FAIL:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print(f"PASS: {len(points)} points, map={site.get('map_id')}, order={result['order']}")


if __name__ == "__main__":
    main()
