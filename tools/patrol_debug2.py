#!/usr/bin/env python3
"""直接调 patrol 的 decision 逻辑段落（从 car/patrol.py 内部拷贝），
排除是 print 或阈值划界路径问题。"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/pi/ZZZ")
# 直接 import patrol 只会执行 main —— 所以手工拷贝决策函数
# 由 LidarA1 转来
from car.lidar_a1 import LidarA1  # noqa: E402

GO_CLEAR = 0.6
STOP = 0.25

def fwd_min(pts, half_deg=30.0):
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
        if side == "R" and -120 < deg < -30:
            best = d if best is None else min(best, d)
    return best

lidar = LidarA1(LidarA1.find_port() or "/dev/rplidar")
lidar.start()
for i in range(5):
    time.sleep(0.9)
    pts = lidar.latest_frame()
    print(f"t+{i+1}s n={len(pts)}  (>60 才判断)", flush=True)
    if len(pts) < 60:
        continue
    front = fwd_min(pts)
    left = side_min(pts, "L")
    right = side_min(pts, "R")
    left = left if left is not None else 0.0
    right = right if right is not None else 0.0
    if front is None or front > GO_CLEAR:
        act = "直行"
    else:
        if left > right:
            act = f"左绕 L{left:.2f} R{right:.2f}"
        else:
            act = f"右绕 R{right:.2f} L{left:.2f}"
        if front < STOP:
            act += " 急停"
    print("  Decision:", act, flush=True)
lidar.stop()
