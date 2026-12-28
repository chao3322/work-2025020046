#!/usr/bin/env python3
import math
import sys
import yaml

REQUIRED_POINT = ("name", "x", "y", "yaw")
REQUIRED_BOUNDS = ("xmin", "xmax", "ymin", "ymax")


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def validate(site_path, wp_path, expected_map=None):
    errors = []

    try:
        site = load_yaml(site_path)
    except Exception as e:
        return [f"site.yaml 解析失败: {e}"]
    try:
        wp = load_yaml(wp_path)
    except Exception as e:
        return [f"waypoints.yaml 解析失败: {e}"]

    # ---- site ----
    if not isinstance(site, dict):
        errors.append("site: 顶层必须是映射")
    else:
        map_id = site.get("map_id")
        if not isinstance(map_id, str) or not map_id.strip():
            errors.append("site: map_id 必须是非空字符串")
        elif expected_map is not None and map_id != expected_map:
            errors.append(f"site: map_id={map_id!r} 与预期 {expected_map!r} 不一致")

        bounds = site.get("bounds")
        if not isinstance(bounds, dict):
            errors.append("site: 缺少 bounds 映射")
        else:
            for k in REQUIRED_BOUNDS:
                if k not in bounds:
                    errors.append(f"site.bounds: 缺少字段 {k}")
                elif not is_num(bounds[k]):
                    errors.append(f"site.bounds.{k}: 必须是有限数值")
            if all(is_num(bounds.get(k)) for k in REQUIRED_BOUNDS):
                if bounds["xmin"] >= bounds["xmax"]:
                    errors.append("site.bounds: xmin 必须小于 xmax")
                if bounds["ymin"] >= bounds["ymax"]:
                    errors.append("site.bounds: ymin 必须小于 ymax")

        device = site.get("device")
        if not isinstance(device, dict):
            errors.append("site: 缺少 device 映射")
        else:
            for k in ("x", "y"):
                if k not in device:
                    errors.append(f"site.device: 缺少字段 {k}")
                elif not is_num(device[k]):
                    errors.append(f"site.device.{k}: 必须是有限数值")

    # ---- waypoints ----
    if not isinstance(wp, dict):
        errors.append("waypoints: 顶层必须是映射")
    else:
        if wp.get("frame") != "map":
            errors.append(f"waypoints: frame 应为 'map'，实际 {wp.get('frame')!r}")
        points = wp.get("points")
        if not isinstance(points, list):
            errors.append("waypoints: points 必须是列表")
        elif len(points) != 1:
            errors.append(f"waypoints: points 必须只含一个点，实际 {len(points)} 个")
        else:
            p = points[0]
            if not isinstance(p, dict):
                errors.append("waypoints: 点位必须是映射")
            else:
                for k in REQUIRED_POINT:
                    if k not in p:
                        errors.append(f"waypoints: 点位缺少字段 {k}")
                if "name" in p and (not isinstance(p["name"], str) or not p["name"].strip()):
                    errors.append("waypoints: name 必须是非空字符串")
                for k in ("x", "y", "yaw"):
                    if k in p and not is_num(p[k]):
                        errors.append(f"waypoints: {k} 必须是有限数值")

                b = site.get("bounds") if isinstance(site, dict) else None
                if (isinstance(b, dict) and all(is_num(b.get(k)) for k in REQUIRED_BOUNDS)
                        and all(is_num(p.get(k)) for k in ("x", "y"))):
                    if not (b["xmin"] <= p["x"] <= b["xmax"] and b["ymin"] <= p["y"] <= b["ymax"]):
                        errors.append(
                            f"waypoints: 点位 ({p['x']}, {p['y']}) 超出停车边界 "
                            f"[{b['xmin']}, {b['xmax']}] x [{b['ymin']}, {b['ymax']}]")

    return errors


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: validate_config.py <site.yaml> <waypoints.yaml> [expected_map_id]")
        sys.exit(2)
    expected = sys.argv[3] if len(sys.argv) > 3 else None
    errs = validate(sys.argv[1], sys.argv[2], expected)
    if errs:
        print("FAIL:")
        for e in errs:
            print("  -", e)
        sys.exit(1)
    print("PASS: 配置合法")