#!/usr/bin/env python3
"""LidarA1 debug 冒烟：开 debug 观察首包与丢弃计数。"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/pi/ZZZ")
from car.lidar_a1 import LidarA1  # noqa: E402

lidar = LidarA1(LidarA1.find_port() or "/dev/rplidar", debug=True)
lidar.start()
for i in range(8):
    time.sleep(0.8)
    frame = lidar.latest_frame()
    print(f"t+{(i+1)*0.8:.1f}s 点数={len(frame)}", flush=True)
    if len(frame) > 60:
        dists = [round(d, 2) for _, d in frame]
        print(f"距离 {min(dists):.2f}~{max(dists):.2f} m")
        break
lidar.stop()
