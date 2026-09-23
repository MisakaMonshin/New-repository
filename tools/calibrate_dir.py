#!/usr/bin/env python3
"""雷达安装方向一键标定：按提示放两次纸箱，直接打印 patrol 参数。

流程（约 40 秒，需一人配合）：
  1. 纸箱拿开、人退 2m 外 → 测背景
  2. 纸箱放车【正前】约 1m → 测
  3. 纸箱移到车【正左】约 1m → 测
输出：--angle-offset（车头安装偏角）与 --flip（左右镜像）。

    python3 tools/calibrate_dir.py
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from car.lidar_a1 import LidarA1  # noqa: E402

SECTORS = 36  # 10° 一格


def snap(msg: str, lidar: "LidarA1") -> list:
    input(f"{msg}，准备好后回车…")
    time.sleep(2.2)                    # 等雷达出完整新帧
    bins = [set() for _ in range(SECTORS)]
    for a, d in lidar.latest_frame():
        deg = (math.degrees(a) + 180) % 360 - 180
        idx = int((deg + 180) // 10) % SECTORS
        if 0.3 <= d <= 2.0:            # 纸箱距离带（排除车体 0.2m 与远墙）
            bins[idx].add(round(d, 1))
    return bins


def diff_sector(bg: list, cur: list):
    """相对背景新增回波最多的扇区 → (中心角°, 新点数)。"""
    best, best_n = None, 0
    for i in range(SECTORS):
        n = len(cur[i] - bg[i])
        if n > best_n:
            best, best_n = i, n
    if best is None:
        return None, 0
    return -180 + best * 10 + 5, best_n


def main() -> int:
    lidar = LidarA1(LidarA1.find_port() or "/dev/rplidar")
    lidar.start()
    try:
        bg = snap("【1/3】把纸箱【完全拿开】、人退到 2m 外", lidar)
        fd, fn = diff_sector(bg, snap("【2/3】纸箱放【车的正前方】约 1m（车不动，以车为参照）", lidar))
        ld, ln = diff_sector(bg, snap("【3/3】纸箱移到【车的正左侧】约 1m（相对车，不是相对原位置）", lidar))
    finally:
        lidar.stop()

    print(f"正前箱出现角 = {fd}°（新点 {fn}）")
    print(f"正左箱出现角 = {ld}°（新点 {ln}）")
    if fd is None or ld is None or fn < 2 or ln < 2:
        print("→ 新点太少：确认纸箱放好（1m 左右、别贴车体遮挡方向）后重试")
        return 1

    # 约定：车头=0°、顺时针为右。正左箱应落在车头角 -90°（逆时针）。
    delta = ((ld - fd + 180) % 360) - 180
    flip = delta > 0
    offset = -fd if flip else fd
    extra = " --flip" if flip else ""
    print(f"左相对前的角度差 = {delta:.0f}°（应≈-90；正号说明左右镜像）")
    print(f"→ 参数：--angle-offset {offset:.0f}{extra}")
    print(f"   验证：python3 car/patrol.py --dry --seconds 8 --angle-offset {offset:.0f}{extra}")
    print(f"   实跑：python3 car/patrol.py --seconds 45 --speed 20 --angle-offset {offset:.0f}{extra}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
