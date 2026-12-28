#!/usr/bin/env python3
"""Convert week5_stop.bag into the CSVs used by the Week 5 scripts.

Usage:
    python3 code/bag_to_csv.py /path/to/week5_stop.bag [--out data]

Requires: pip install rosbags lz4
The original bag (~398 MB) is kept in the group share; only the derived CSVs
are committed under data/.
"""
import argparse
import csv
import math
import struct
from pathlib import Path

from rosbags.rosbag1 import Reader

HERE = Path(__file__).resolve().parent
WK = HERE.parent


def rd_str(buf, off):
    (n,) = struct.unpack_from("<I", buf, off)
    return buf[off + 4: off + 4 + n].decode("utf-8", "replace"), off + 4 + n


def rd_header(buf, off):
    seq, sec, nsec = struct.unpack_from("<III", buf, off)
    off += 12
    frame, off = rd_str(buf, off)
    return seq, sec, nsec, frame, off


def rd_doubles(buf, off, n):
    return struct.unpack_from("<" + "d" * n, buf, off), off + 8 * n


def quat_to_yaw(x, y, z, w):
    return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


def parse_odom(raw):
    seq, sec, nsec, frame, off = rd_header(raw, 0)
    child, off = rd_str(raw, off)
    pose, off = rd_doubles(raw, off, 7)
    off += 36 * 8
    twist, off = rd_doubles(raw, off, 6)
    return seq, sec * 10**9 + nsec, frame, child, pose, twist


def parse_pose(raw):
    seq, sec, nsec, frame, off = rd_header(raw, 0)
    pose, off = rd_doubles(raw, off, 7)
    return seq, sec * 10**9 + nsec, frame, pose


def parse_tf(raw):
    (n,) = struct.unpack_from("<I", raw, 0)
    off = 4
    out = []
    for _ in range(n):
        seq, sec, nsec, frame, off = rd_header(raw, off)
        child, off = rd_str(raw, off)
        trans, off = rd_doubles(raw, off, 3)
        rot, off = rd_doubles(raw, off, 4)
        out.append((seq, sec * 10**9 + nsec, frame, child, trans, rot))
    return out


def parse_img(raw):
    seq, sec, nsec, frame, off = rd_header(raw, 0)
    height, width = struct.unpack_from("<II", raw, off)
    off += 8
    enc, off = rd_str(raw, off)
    off += 1  # is_bigendian
    (step,) = struct.unpack_from("<I", raw, off)
    off += 4
    (dlen,) = struct.unpack_from("<I", raw, off)
    return seq, sec * 10**9 + nsec, frame, width, height, enc, step, dlen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bag")
    ap.add_argument("--out", default=str(WK / "data"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    odom_rows, pose_rows, tf_rows, img_rows = [], [], [], []
    with Reader(args.bag) as r:
        for conn, t, raw in r.messages():
            topic = conn.topic
            if topic == "/odom":
                seq, stamp, frame, child, pose, twist = parse_odom(raw)
                odom_rows.append((t, stamp, seq, frame, child, *pose, *twist))
            elif topic == "/amcl_pose":
                seq, stamp, frame, pose = parse_pose(raw)
                yaw = quat_to_yaw(pose[3], pose[4], pose[5], pose[6]) * 180 / math.pi
                pose_rows.append((t, stamp, seq, frame, *pose, yaw))
            elif topic in ("/tf", "/tf_static"):
                for seq, stamp, frame, child, trans, rot in parse_tf(raw):
                    tf_rows.append((t, stamp, seq, frame, child, *trans, *rot))
            elif topic.endswith("/rgb/image0"):
                seq, stamp, frame, w, h, enc, step, dlen = parse_img(raw)
                img_rows.append((t, stamp, seq, frame, w, h, enc, step, dlen))

    with open(out / "odom.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["bag_t", "stamp_ns", "seq", "frame_id", "child_frame_id", "px", "py", "pz",
                    "qx", "qy", "qz", "qw", "vx", "vy", "vz", "wx", "wy", "wz"])
        w.writerows(odom_rows)
    with open(out / "amcl_pose.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["bag_t", "stamp_ns", "seq", "frame_id", "px", "py", "pz",
                    "qx", "qy", "qz", "qw", "yaw_deg"])
        w.writerows(pose_rows)
    with open(out / "tf.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["bag_t", "stamp_ns", "seq", "parent", "child", "tx", "ty", "tz",
                    "qx", "qy", "qz", "qw"])
        w.writerows(tf_rows)
    with open(out / "images.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["bag_t", "stamp_ns", "seq", "frame_id", "width", "height",
                    "encoding", "step", "data_len"])
        w.writerows(img_rows)

    print("odom", len(odom_rows), "amcl", len(pose_rows), "tf", len(tf_rows), "images", len(img_rows))
    if odom_rows:
        print("odom frame:", odom_rows[0][3], "->", odom_rows[0][4],
              "span_s:", round((odom_rows[-1][1] - odom_rows[0][1]) / 1e9, 3))


if __name__ == "__main__":
    main()
