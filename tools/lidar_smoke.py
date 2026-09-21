#!/usr/bin/env python3
#!/usr/bin/env python3
"""雷达冒烟测试 V3（修复后版本，角度单位为弧度、距离单位为米）。"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/pi/ZZZ")
from car.lidar_a1 import LidarA1  # noqa: E402

lidar = LidarA1(LidarA1.find_port() or "/dev/rplidar")
lidar.start()
frame = None
for _ in range(8):
    time.sleep(0.8)
    frame = lidar.latest_frame()
    if len(frame) > 60:
        break
print("最新单圈点数:", len(frame))
if frame:
    degs = sorted((round(math.degrees(a), 1) % 360) for a, _ in frame)
    dists = [round(d, 2) for _, d in frame]
    print(f"角范围: {degs[0]}~{degs[-1]}° | 距离: {min(dists):.2f}~{max(dists):.2f} m | 点数 {len(frame)}")
lidar.stop()
