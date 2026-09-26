#!/usr/bin/env python3
"""灯光跟随（物体跟随·第三手）：追踪强光源（手机手手电筒），复杂环境零误检。

原理：亮斑阈值分割（HSV 高 V 低 S = 白光核心）→ 最大亮斑质心 → 差速跟随。
桌子/纸箱/人都不发光——从机理上不存在"被假目标吸引"；阈值分割全帧率，
响应远快于 NN 检测（2.3FPS）。安全链复用：贴近自动停 + 雷达近障刹车 + 限时自停。

    python3 car/follow_light.py --seconds 60 --speed 20
    python3 car/follow_light.py --v-th 200 --near-area 0.02

看点：手机一挥车就跟着走；光斑占画面 ≥2%（贴近）自动停；0.35m 内有障碍急刹。
"""
from __future__ import annotations

import argparse
import math
import os
import signal
import sys
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import cv2  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from car import protocol as P  # noqa: E402
from car.rosmaster import Rosmaster  # noqa: E402

QUIT = False


def _mark_quit(signum, frame) -> None:  # noqa: ARG001
    global QUIT
    QUIT = True


signal.signal(signal.SIGTERM, _mark_quit)
signal.signal(signal.SIGINT, _mark_quit)

STEER_S = [0.0]
NEAR_N = [0]


def find_light(frame, v_th: int, ignore_top: float = 0.18,
               ignore_bottom: float = 0.22, v_core: int = 248):
    """最大"手电核心"亮斑 → (cx 归一化, 面积占比) 或 None。

    空间裁剪：顶部（吊灯）+ 底部（地板反光带——实测最大的饱和斑就在画面底部中央）。
    评分：核心像素数×1000 + 面积。
    """
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    v = hsv[:, :, 2]
    mask = cv2.inRange(hsv, (0, 0, v_th), (180, 90, 255))
    if ignore_top > 0:
        mask[: int(mask.shape[0] * ignore_top), :] = 0      # 忽略顶部（吊灯区）
    if ignore_bottom > 0:
        mask[int(mask.shape[0] * (1.0 - ignore_bottom)):, :] = 0   # 忽略底部（地板反光）
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, stats, cent = cv2.connectedComponentsWithStats(mask, 8)
    if n <= 1:
        return None
    best, best_score = None, -1
    for i in range(1, n):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if area < 30:                                # 噪点
            continue
        core = int((v[lab == i] >= v_core).sum())    # 近饱和像素 = 手电核心
        score = core * 1000 + area
        if score > best_score:
            best, best_score = i, score
    if best is None:
        return None
    h, w = frame.shape[:2]
    return cent[best][0] / w, int(stats[best, cv2.CC_STAT_AREA]) / float(h * w)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--port", default="/dev/myserial")
    ap.add_argument("--speed", type=int, default=20)
    ap.add_argument("--steer-max", type=float, default=45.0)
    ap.add_argument("--steer-sign", type=float, default=1.0)
    ap.add_argument("--seconds", type=int, default=60)
    ap.add_argument("--v-th", type=int, default=200, help="亮度阈值（越高越只认强光）")
    ap.add_argument("--ignore-top", type=float, default=0.18,
                    help="忽略画面顶部比例（吊灯多在顶部）；0=不过滤")
    ap.add_argument("--ignore-bottom", type=float, default=0.22,
                    help="忽略画面底部比例（手电照地的反光带）；0=不过滤")
    ap.add_argument("--near-area", type=float, default=0.28,
                    help="贴近停车阈值（光斑占画面比）：约 0.5m≈20%%、0.4m≈28%%；调大=跟得更近")
    ap.add_argument("--no-lidar-stop", action="store_true",
                    help="关闭雷达近障刹车（默认开：车头 ±30° <0.35m 即刹）")
    args = ap.parse_args()

    car = None
    if not args.dry:
        car = Rosmaster(port=args.port, car_type=P.CARTYPE_X3)
        car.start_receive()
        car.set_car_type(P.CARTYPE_X3)

    cap = cv2.VideoCapture("/dev/video0", cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        print("相机打开失败")
        return 2
    for _ in range(8):
        cap.read()

    lidar = None
    if not args.no_lidar_stop:                       # 防撞墙：近障刹车优先于跟随
        try:
            from car.lidar_a1 import LidarA1
            lidar = LidarA1(LidarA1.find_port() or "/dev/rplidar")
            lidar.start()
            print("近障刹车已启用：车头 ±30° 内 <0.35m 即刹", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"雷达不可用，近障刹车关闭: {exc}", flush=True)
            lidar = None

    try:
        deadline = time.time() + args.seconds if args.seconds > 0 else None
        while not QUIT and (deadline is None or time.time() < deadline):
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.05)
                continue
            tgt = find_light(frame, args.v_th, args.ignore_top, args.ignore_bottom)
            if tgt is None:
                NEAR_N[0] = 0
                if car:
                    car.stop_motion()
                print("无光斑 → 停车", flush=True)
                time.sleep(0.15)
                continue
            cx, area = tgt
            err = (cx - 0.5) * 2.0
            steer_t = max(-args.steer_max, min(args.steer_max, err * args.steer_max)) * args.steer_sign
            STEER_S[0] = STEER_S[0] * 0.5 + steer_t * 0.5
            steer = STEER_S[0]
            if lidar is not None:
                hits = [d for a, d in lidar.latest_frame()
                        if abs((math.degrees(a) + 180.0) % 360.0 - 180.0) <= 30 and d < 0.35]
                if len(hits) >= 3:
                    if car:
                        car.stop_motion()
                    print(f"area={area:.4f} err={err:+.2f} | 近障刹车（防撞墙）", flush=True)
                    time.sleep(0.15)
                    continue
            if area < args.near_area:
                NEAR_N[0] = 0
                if car:
                    car.drive_arc(args.speed, steer)
                act = f"go steer={steer:+.0f}"
            else:
                NEAR_N[0] += 1
                if car and NEAR_N[0] >= 3:
                    car.stop_motion()
                    act = "贴近光斑 → 停车（3 帧确认）"
                elif car:
                    car.rotate(steer)                  # 近而不前：原地转向对准光源
                    act = f"近距对准 {NEAR_N[0]}/3 steer={steer:+.0f}"
                else:
                    act = f"(dry) 近距对准 {NEAR_N[0]}/3"
            print(f"area={area:.4f} err={err:+.2f} | {act}", flush=True)
            time.sleep(0.05)                          # 亮斑分割轻，可跑 ~15FPS
    except KeyboardInterrupt:
        pass
    finally:
        if car:
            car.reset_car_state()
            car.close()
        if lidar:
            lidar.stop()
        cap.release()
        print("\n[follow_light] 已安全停车并退出", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
