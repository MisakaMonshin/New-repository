#!/usr/bin/env python3
"""逐秒观察 patrol 的点数和决策（诊断用）。"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/pi/ZZZ")
from car.lidar_a1 import LidarA1  # noqa: E402

lidar = LidarA1(LidarA1.find_port() or "/dev/rplidar")
lidar.start()
for i in range(8):
    time.sleep(1.0)
    frame = lidar.latest_frame()
    print(f"t+{i+1}s 单圈点数={len(frame)}")
    if frame:
        front = None
        left = None
        right = None
        import math
        for a, d in frame:
            deg = (math.degrees(a) + 360) % 360
            if deg <= 30 or deg >= 330:
                front = d if front is None else min(front, d)
            elif 30 < deg < 120:
                left = d if left is None else min(left, d)
            elif 240 < deg < 300:
                right = d if right is None else min(right, d)
        f_s = "--" if front is None else f"{front:.2f}"
        l_s = "--" if left is None else f"{left:.2f}"
        r_s = "--" if right is None else f"{right:.2f}"
        print(f"  front={f_s}m left={l_s}m right={r_s}m")
lidar.stop()
