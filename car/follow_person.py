#!/usr/bin/env python3
"""物体跟随（基础项 6 三任务之一）：yolov5s 识别人 → 阿克曼转向跟随。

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

from car import protocol as P  # noqa: E402
from car.rosmaster import Rosmaster  # noqa: E402


def largest_person(frame):
    """目标锁定式选人：优先延续上一帧目标；无延续则取框最高者。返回 (cx, height_ratio)。"""
    res = model(frame, size=320)
    df = res.pandas().xyxy[0]
    df = df[df.name == "person"]
    if df.empty:
        return None
    h, w = frame.shape[:2]
    df = df.assign(cx=(df.xmin + df.xmax) / 2.0 / w,
                   height=(df.ymax - df.ymin) / h)
    global LAST_CX
    if LAST_CX is not None:                       # 目标锁定：抗多目标干扰
        df = df.assign(dist=(df.cx - LAST_CX).abs())
        locked = df[df.dist <= 0.25]
        row = locked.loc[locked.dist.idxmin()] if not locked.empty \
            else df.loc[df.height.idxmax()]
    else:
        row = df.loc[df.height.idxmax()]
    LAST_CX = float(row.cx)
    return float(row.cx), float(row.height)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="只检测打印，不动车")
    ap.add_argument("--port", default="/dev/myserial")
    ap.add_argument("--speed", type=int, default=25, help="直线跟随速度(0-100)")
    ap.add_argument("--near-height", type=float, default=0.55,
                    help="人体框高度占比超过此值视为已贴近（连续两帧确认，停车）")
    ap.add_argument("--steer-sign", type=float, default=1.0,
                    help="转向符号，若现场反向则 -1")
    ap.add_argument("--steer-max", type=float, default=45.0,
                    help="最大转向偏角(°)，协议上限 45（越大越灵敏）")
    ap.add_argument("--seconds", type=int, default=0,
                    help="限时自停（秒），0 = 不限时；演示务必设值")
    args = ap.parse_args()

    print("加载 yolov5s（本地）...", flush=True)
    global model
    model = torch.hub.load("/home/pi/yolov5-master", "custom",
                           path="/home/pi/yolov5-master/yolov5s.pt", source="local")
    model.conf = 0.45

    car = None
    if not args.dry:
        car = Rosmaster(port=args.port, car_type=P.CARTYPE_R2)
        car.start_receive()
        car.set_car_type(P.CARTYPE_R2)

    cap = cv2.VideoCapture("/dev/video0", cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        print("相机打开失败")
        return 2

    for _ in range(8):
        cap.read()

    drv = {"speed": None}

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
                    car.set_car_run(0, 0)
                    drv["speed"] = None
                print("未检测到人 → 停车", flush=True)
                time.sleep(0.3)
                continue
            cx, height = tgt
            err = (cx - 0.5) * 2.0                     # -1 左 .. +1 右
            steer = max(-args.steer_max, min(args.steer_max, err * args.steer_max)) * args.steer_sign
            if height < args.near_height:
                if car:
                    if drv["speed"] != args.speed:
                        car.set_car_run(1, args.speed)   # 运动指令只在变速时发
                        drv["speed"] = args.speed
                    car.set_akm_steering_angle(int(steer), ctrl_car=True)  # 转向最后发
                act = f"go steer={steer:+.0f}"
            elif car:                                   # 高度阈值连续两帧确认
                car.set_akm_steering_angle(0)
                car.set_car_run(0, 0)
                drv["speed"] = None
                act = "贴太近 → 停车"
            else:
                act = f"(dry) steer={steer:+.0f}"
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
        cap.release()
        print("\n[follow] 已安全停车并退出", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
