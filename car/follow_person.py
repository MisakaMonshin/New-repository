#!/usr/bin/env python3
"""物体跟随（基础项 6 三任务之一）：yolov5s 识别人 → 差速转向跟随（X3 麦轮四驱）。

无显示环境、纯 CPU。先 ``--dry`` 只看不跑；实测阶段若方向相反加 ``--steer-sign -1``。

    cd ~/ZZZ && sudo pkill -f rosmaster_main.py
    python3 car/follow_person.py --dry
    python3 car/follow_person.py
"""
from __future__ import annotations

import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import argparse
import math
import signal
import sys
import time
from pathlib import Path

import cv2
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, "/home/pi/yolov5-master")

from car import protocol as P  # noqa: E402
from car.rosmaster import Rosmaster  # noqa: E402

QUIT = False


def _mark_quit(signum, frame) -> None:  # noqa: ARG001
    global QUIT
    QUIT = True


signal.signal(signal.SIGTERM, _mark_quit)
signal.signal(signal.SIGINT, _mark_quit)

LAST_CX = None   # 目标锁定状态：上一帧目标中心（归一化）
LAST_H = 0.45    # 锁定目标的身高占比（防抢锁：拒绝突然变大/变小者）
LOST_N = [0]     # 丢失帧计数（宽限 ~3s 不解锁，防闪断被近处假目标夺走）
NEAR_N = [0]     # 贴近确认帧计数（连续 3 帧才停车，防抖）
STEER_S = [0.0]  # 转向平滑状态（一阶低通，缓解差速转向生硬）

from car import protocol as P  # noqa: E402
from car.rosmaster import Rosmaster  # noqa: E402


def _dark_lower(frame, x0, x1, y0, y1, w, h):
    """框下半暗像素占比：黑裤子/深色衣物目标高，白纸箱≈0（用户实测方案）。"""
    xa, xb = int(max(0, x0)), int(min(w, x1))
    ya, yb = int((y0 + y1) / 2.0), int(min(h, y1))
    roi = frame[ya:yb, xa:xb]
    if roi.size == 0:
        return 0.0
    return float((roi.mean(axis=2) < 80).mean())


def largest_person(frame):
    """目标锁定选人 + 四道防抢锁：
    ① 形状过滤：宽扁腿碎片、细长桌腿条（宽度过小）、贴脸巨框（>0.92）全滤；
    ② 深色下摆特征（黑裤子）：下半框暗像素 <6% 排除（白纸箱）、≥20% 优先；
    ③ 丢失宽限 ~3s 不解锁；④ 锁定后高度连续性（0.4×~2.2×）。"""
    global LAST_CX, LAST_H
    res = model(frame, size=320)
    df = res.pandas().xyxy[0]
    df = df[df.name == "person"]
    if df.empty:
        LOST_N[0] += 1
        if LOST_N[0] >= 8:                       # 2.3FPS × 8 帧 ≈ 3.5s 宽限
            LAST_CX = None
        return None
    LOST_N[0] = 0
    h, w = frame.shape[:2]
    df = df.assign(cx=(df.xmin + df.xmax) / 2.0 / w,
                   height=(df.ymax - df.ymin) / h,
                   width=(df.xmax - df.xmin) / w,
                   ar=(df.ymax - df.ymin) / (df.xmax - df.xmin + 1e-6))
    df = df[(df.ar >= 1.2) & (df.height >= 0.15) & (df.height <= 0.92) & (df.width >= 0.05)]
    if df.empty:
        return None
    df = df.assign(dark=[_dark_lower(frame, r.xmin, r.xmax, r.ymin, r.ymax, w, h)
                         for r in df.itertuples()])
    df = df[df.dark >= 0.06]                     # 白纸箱（下半几乎无暗像素）直接排除
    if df.empty:
        return None

    def _pick(pool, by_dist=None):
        strong = pool[pool.dark >= 0.2]           # 黑裤子等深色下摆优先
        if not strong.empty:
            pool = strong
        if by_dist is not None:
            return pool.loc[pool.dist.idxmin()]
        return pool.loc[pool.height.idxmax()]

    if LAST_CX is not None:                       # 锁定态：原位置优先 + 高度连续性
        df = df.assign(dist=(df.cx - LAST_CX).abs())
        locked = df[df.dist <= 0.35]
        if not locked.empty:
            stable = locked[(locked.height >= 0.4 * LAST_H) &
                            (locked.height <= 2.2 * LAST_H)]
            row = _pick(stable if not stable.empty else locked, by_dist=True)
        else:
            near = df[df.height <= 0.65]
            row = _pick(near if not near.empty else df)
    else:
        near = df[df.height <= 0.65]
        row = _pick(near if not near.empty else df)
    LAST_CX = float(row.cx)
    LAST_H = float(row.height)
    return float(row.cx), float(row.height)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="只检测打印，不动车")
    ap.add_argument("--port", default="/dev/myserial")
    ap.add_argument("--speed", type=int, default=25, help="直线跟随速度(0-100)")
    ap.add_argument("--near-height", type=float, default=0.75,
                    help="贴近停车阈值（身高占比）：越高越不易误停，0.75≈人贴到 0.8m 内才停")
    ap.add_argument("--steer-sign", type=float, default=1.0,
                    help="转向符号，若现场反向则 -1")
    ap.add_argument("--steer-max", type=float, default=45.0,
                    help="最大转向偏角(°)，协议上限 45（越大越灵敏）")
    ap.add_argument("--seconds", type=int, default=0,
                    help="限时自停（秒），0 = 不限时；演示务必设值")
    ap.add_argument("--no-lidar-stop", action="store_true",
                    help="关闭雷达近障刹车（默认开：车头 ±30° 内 <0.35m 有障碍即刹，防撞墙）")
    args = ap.parse_args()

    print("加载 yolov5s（本地）...", flush=True)
    global model
    model = torch.hub.load("/home/pi/yolov5-master", "custom",
                           path="/home/pi/yolov5-master/yolov5s.pt", source="local")
    model.conf = 0.55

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
    if not args.no_lidar_stop:                       # 防撞墙：雷达近障刹车（最后一道闸）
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
            tgt = largest_person(frame)
            if tgt is None:
                global LAST_CX
                LAST_CX = None                            # 丢失即解锁
                if car:
                    car.stop_motion()
                NEAR_N[0] = 0
                print("未检测到人 → 停车", flush=True)
                time.sleep(0.3)
                continue
            cx, height = tgt
            err = (cx - 0.5) * 2.0                     # -1 左 .. +1 右
            steer_t = max(-args.steer_max, min(args.steer_max, err * args.steer_max)) * args.steer_sign
            STEER_S[0] = STEER_S[0] * 0.5 + steer_t * 0.5   # 一阶平滑，缓解生硬
            steer = STEER_S[0]
            if lidar is not None:                    # 近障刹车优先于跟随（防撞墙/桌）
                hits = [d for a, d in lidar.latest_frame()
                        if abs((math.degrees(a) + 180.0) % 360.0 - 180.0) <= 30 and d < 0.35]
                if len(hits) >= 3:
                    if car:
                        car.stop_motion()
                    print(f"height={height:.3f} err={err:+.2f} | 近障刹车（防撞墙）", flush=True)
                    time.sleep(0.15)
                    continue
            if height < args.near_height:
                NEAR_N[0] = 0
                if car:
                    car.drive_arc(args.speed, steer)   # X3 差速：单条 0x12 行进+转向
                act = f"go steer={steer:+.0f}"
            else:
                NEAR_N[0] += 1                         # 连续 3 帧确认才停，防误停
                if car and NEAR_N[0] >= 3:
                    car.stop_motion()
                    act = "贴近 → 停车（3 帧确认）"
                elif car:
                    car.drive_arc(args.speed, steer)
                    act = f"接近中 {NEAR_N[0]}/3 steer={steer:+.0f}"
                else:
                    act = f"(dry) 接近中 {NEAR_N[0]}/3"
            print(f"height={height:.3f} err={err:+.2f} | {act}", flush=True)
            if deadline:
                print(f"剩余 {max(0, deadline - time.time()):.0f}s", end="\r", flush=True)
            time.sleep(0.15)
    except KeyboardInterrupt:
        pass
    finally:
        if car:
            car.reset_car_state()   # 任何退出路径都安全停车
            car.close()
        if lidar:
            lidar.stop()
        cap.release()
        print("\n[follow] 已安全停车并退出", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
