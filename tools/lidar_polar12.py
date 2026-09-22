#!/usr/bin/env python3
"""12 方位极坐标扫描：确认雷达 0° 与车头的安装偏移。"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/pi/ZZZ")
from car.lidar_a1 import LidarA1  # noqa: E402

lidar = LidarA1(LidarA1.find_port() or "/dev/rplidar")
lidar.start()
time.sleep(2.0)
frame = lidar.latest_frame()
print("点数:", len(frame))
# 12 个 30° 扇区：0° 起（我们的坐标约定：deg∈(-180,180]，0=驱动解析的零点）
bins = [None] * 12
for a, d in frame:
    deg = (math.degrees(a) + 180) % 360 - 180
    idx = int((deg + 180) // 30) % 12          # 0..11，0 表示 -180..-150（左后）
    bins[idx] = d if bins[idx] is None else min(bins[idx], d)
labels = ["-150~-180", "-120~-150", "-90~-120", "-60~-90", "-30~-60", "0~-30",
          "0~30", "30~60", "60~90", "90~120", "120~150", "150~180"]
for i, d in enumerate(bins):
    s = "--" if d is None else f"{d:.2f}m"
    print(f"扇区 {labels[i]:>10}: {s}")
lidar.stop()
