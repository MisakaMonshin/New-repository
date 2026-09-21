#!/usr/bin/env python3
"""patrol.py 各模块单独冒烟：LidarA1 + fwd_min + side_min + 决策。"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/pi/ZZZ")
from car.lidar_a1 import LidarA1  # noqa: E402

lidar = LidarA1(LidarA1.find_port() or "/dev/rplidar")
lidar.start()

def fwd_min(pts, half_deg=30):
    best = None
    for a, d in pts:
        deg = (math.degrees(a) + 360) % 360
        if deg <= half_deg or deg >= 360 - half_deg:
            best = d if best is None else min(best, d)
    return best

def side_min(pts, side):
    best = None
    for a, d in pts:
        deg = (math.degrees(a) + 360) % 360
        if side == "L" and 30 < deg < 120:
            best = d if best is None else min(best, d)
        if side == "R" and 240 < deg < 330:
            best = d if best is None else min(best, d)
    return best

for i in range(5):
    time.sleep(1.0)
    pts = lidar.latest_frame()
    n = len(pts)
    if n:
        front = fwd_min(pts)
        left = side_min(pts, "L")
        right = side_min(pts, "R")
        act = "直行(>=0.6m 或 空)" if (front is None or front > 0.6) else "绕行决策待定"
        f = "--" if front is None else f"{front:.2f}"
        l = "--" if left is None else f"{left:.2f}"
        r = "--" if right is None else f"{right:.2f}"
        print(f"t+{i+1}s n={n} front={f} L={l} R={r} => {act}")
    else:
        print(f"t+{i+1}s n=0")
lidar.stop()
