#!/usr/bin/env python3
"""自动寻路避障（Patrol）：雷达扫描 → 选空旷方向 → 底盘直行/转向。--seconds 限时自停。

    cd ~/ZZZ && sudo pkill -f rosmaster_main.py
    python3 car/patrol.py --dry
    python3 car/patrol.py --seconds 45 --speed 20
"""
from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from car import protocol as P  # noqa: E402
from car.lidar_a1 import LidarA1  # noqa: E402
from car.rosmaster import Rosmaster  # noqa: E402

GO_CLEAR = 0.60


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--port", default="/dev/myserial")
    ap.add_argument("--seconds", type=int, default=45)
    ap.add_argument("--speed", type=int, default=20)
    ap.add_argument("--stop-dist", type=float, default=0.25)
    ap.add_argument("--steer-sign", type=float, default=1.0)
    args = ap.parse_args()

    # 角度约定：雷达回 0..2π rad（顺时针），0°=车头方向
    def fwd_min(pts, half_deg=30):
        best = None
        for a, d in pts:
            deg = (math.degrees(a) + 360) % 360
            if deg <= half_deg or deg >= 360 - half_deg:
                best = d if best is None else min(best, d)
        return best

    def side_min(pts, side: str):
        best = None
        for a, d in pts:
            deg = (math.degrees(a) + 360) % 360
            if side == "L" and 30 < deg < 120:
                best = d if best is None else min(best, d)
            if side == "R" and -120 < deg < -30:
                best = d if best is None else min(best, d)
        return best

    QUIT = False
    signal.signal(signal.SIGTERM, lambda *_: globals().__setitem__("QUIT", True))
    signal.signal(signal.SIGINT, lambda *_: globals().__setitem__("QUIT", True))

    lidar = LidarA1(LidarA1.find_port() or "/dev/rplidar")
    car = None if args.dry else Rosmaster(port=args.port, car_type=P.CARTYPE_R2)
    if car:
        car.start_receive()
        car.set_car_type(P.CARTYPE_R2)

    deadline = time.time() + args.seconds
    try:
        while not QUIT and time.time() < deadline:
            time.sleep(0.05)
            pts = lidar.latest_frame()
            if len(pts) < 60:
                continue
            front = fwd_min(pts)
            left = side_min(pts, "L")
            right = side_min(pts, "R")
            left = left if left is not None else 0
            if right is None:
                right = 0
            if front is None or front > GO_CLEAR:
                if car:
                    car.set_car_run(1, args.speed)
                    car.set_akm_steering_angle(0)
                act = "直行"
            else:
                if left > (right if right else 0):
                    steer = 25
                    act = f"左绕 L{left:.2f} R{right:.2f}"
                else:
                    steer = -25
                    act = f"右绕 R{right:.2f} L{left:.2f}"
                if car:
                    car.set_akm_steering_angle(int(steer * args.steer_sign), ctrl_car=True)
                if front < args.stop_dist:
                    if car:
                        car.set_car_run(0, 0)
                    act += f" 前拦{front:.2f} 急停"
            f_str = "--" if front is None else f"{front:.2f}"
            print(f"front={f_str}m | {act}", flush=True)
    finally:
        if car:
            car.reset_car_state()
            car.close()
        lidar.stop()
        print("\n[patrol] 已安全停车并退出", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
