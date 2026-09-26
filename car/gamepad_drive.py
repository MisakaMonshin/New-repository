#!/usr/bin/env python3
"""手柄遥控（借用他组手柄，接上即用）：读 /dev/input/js* 原始事件 → 麦轮全向控制。

接上手柄先"认轴"（不动车，打印各摇杆/按键编号）::

    python3 car/gamepad_drive.py --dry

实控（默认按官方 DragonRise 映射：左摇杆=前后/平移、右摇杆左右=转向；A 停车、B 灯光）::

    python3 car/gamepad_drive.py --seconds 120

不同手柄轴位不同时用参数调整：--axis-fwd 1 --axis-strafe 0 --axis-turn 2 --btn-stop 0 --btn-light 1

安全：拔手柄/无事件 1.5s 自动停车；Ctrl+C / SIGTERM 安全停车。
"""
from __future__ import annotations

import argparse
import glob
import os
import select
import signal
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

EVENT = struct.Struct("<IhBB")   # time u32, value i16, type u8, number u8
TYPE_BTN, TYPE_AXIS = 1, 2

QUIT = False


def _mark_quit(signum, frame) -> None:  # noqa: ARG001
    global QUIT
    QUIT = True


signal.signal(signal.SIGTERM, _mark_quit)
signal.signal(signal.SIGINT, _mark_quit)


def parse_js_event(b: bytes):
    """8 字节 js 事件 → (type, number, value)；长度不足返回 None。"""
    if len(b) < EVENT.size:
        return None
    _, v, typ, num = EVENT.unpack(b[:EVENT.size])
    return typ, num, v


def find_js() -> str:
    for p in sorted(glob.glob("/dev/input/js*")):
        return p
    return ""


def main() -> int:
    ap = argparse.ArgumentParser(description="手柄遥控（js 原始事件，零依赖）")
    ap.add_argument("--dry", action="store_true", help="只认轴：打印摇杆/按键编号，不动车")
    ap.add_argument("--port", default="/dev/myserial")
    ap.add_argument("--device", default="", help="默认自动找 /dev/input/js*")
    ap.add_argument("--seconds", type=int, default=0, help="限时自停（秒），0=不限时")
    ap.add_argument("--axis-fwd", type=int, default=1, help="前后轴号（默认 1=左摇杆Y）")
    ap.add_argument("--axis-strafe", type=int, default=0, help="平移轴号（默认 0=左摇杆X）")
    ap.add_argument("--axis-turn", type=int, default=2, help="转向轴号（默认 2=右摇杆左右）")
    ap.add_argument("--btn-stop", type=int, default=0, help="急停键号（默认 0=A）")
    ap.add_argument("--btn-light", type=int, default=1, help="灯光开关键号（默认 1=B）")
    ap.add_argument("--sign-fwd", type=float, default=1.0,
                    help="前后轴符号（默认 +1=上推为正，官方 DragonRise 口径）")
    ap.add_argument("--sign-strafe", type=float, default=-1.0,
                    help="平移轴符号（默认 -1：右推=右移，官方 axis0 左正右负）")
    ap.add_argument("--sign-turn", type=float, default=-1.0,
                    help="转向轴符号（默认 -1：右推=右转，官方 axis2 左正右负）")
    ap.add_argument("--scale-vx", type=float, default=1.0)
    ap.add_argument("--scale-vy", type=float, default=0.8)
    ap.add_argument("--scale-vz", type=float, default=1.5)
    args = ap.parse_args()

    dev = args.device or find_js()
    if not dev or not os.path.exists(dev):
        print("没找到手柄：插上 USB 后重试（ls /dev/input/js* 确认）")
        return 2
    print(f"手柄设备: {dev}")

    f = open(dev, "rb", buffering=0)
    axes: dict = {}
    btns: dict = {}
    rng: dict = {}
    last_ev = time.time()
    light_on = False

    car = None
    if not args.dry:
        from car import protocol as P
        from car.rosmaster import Rosmaster
        car = Rosmaster(port=args.port, car_type=P.CARTYPE_X3)
        car.start_receive()
        car.set_car_type(P.CARTYPE_X3)

    print("认轴模式" if args.dry else "实控模式",
          "（左摇杆=前后/平移，右摇杆X=转向；A=停 B=灯；拔手柄自动停）")

    try:
        deadline = time.time() + args.seconds if args.seconds > 0 else None
        next_print = 0.0
        while not QUIT and (deadline is None or time.time() < deadline):
            r, _, _ = select.select([f], [], [], 0.05)
            if r:
                b = f.read(EVENT.size * 16)
                for i in range(0, len(b) - EVENT.size + 1, EVENT.size):
                    ev = parse_js_event(b[i:i + EVENT.size])
                    if not ev:
                        continue
                    typ, num, val = ev
                    typ &= 0x7F                     # 去掉 INIT 标志位(0x80)：打开设备时的
                    last_ev = time.time()           # 初始状态通报也含全部轴/键
                    if typ == TYPE_AXIS:
                        axes[num] = val
                    elif typ == TYPE_BTN:
                        pressed = val != 0
                        if pressed and not btns.get(num, False):      # 按键上升沿
                            if num == args.btn_stop and car:
                                car.stop_motion()
                            if num == args.btn_light and car:
                                light_on = not light_on
                                car.set_rgb(*( (255, 255, 255) if light_on else (0, 0, 0) ))
                        btns[num] = pressed

            if args.dry:
                for k, v in axes.items():
                    lo, hi = rng.get(k, (0, 0))
                    rng[k] = (min(lo, v), max(hi, v))
                if time.time() >= next_print:
                    next_print = time.time() + 2.5
                    rs = " ".join(f"轴{k}[{lo:+d},{hi:+d}]"
                                  for k, (lo, hi) in sorted(rng.items()))
                    bn = "键" + "".join(f" {k}" for k, v in sorted(btns.items()) if v)
                    print(f"{rs}{bn}", flush=True)   # 每 2.5s 一行：各轴波动范围
                continue

            # 失控保护：1.5s 无任何事件 → 停车
            stale = time.time() - last_ev > 1.5
            if stale:
                if car:
                    car.set_car_motion(0.0, 0.0, 0.0)
                continue
            if car:
                dead = 0.08
                nf = axes.get(args.axis_fwd, 0) / 32767.0
                ns = axes.get(args.axis_strafe, 0) / 32767.0
                nt = axes.get(args.axis_turn, 0) / 32767.0
                vx = 0.0 if abs(nf) < dead else args.sign_fwd * nf * args.scale_vx
                vy = 0.0 if abs(ns) < dead else args.sign_strafe * ns * args.scale_vy
                vz = 0.0 if abs(nt) < dead else args.sign_turn * nt * args.scale_vz
                car.set_car_motion(vx, vy, vz)
    except KeyboardInterrupt:
        pass
    finally:
        if car:
            car.stop_motion()
            car.close()
        f.close()
        print("\n[gamepad] 已安全停车并退出", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
