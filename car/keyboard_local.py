#!/usr/bin/env python3
"""单窗口键盘遥控（在 ssh 终端里直接跑，验收演示最稳的一条路）。

    cd ~/ZZZ && python3 car/keyboard_local.py

按键（按一下切换状态，X/空格 停车）：
    W 前进    S 后退    A 原地左转    D 原地右转
    J 左横移  K 右横移  X/空格 停    C 回正停
    1/2/3 速度档(20/30/40)   L 灯光开关   Q 退出

安全：Ctrl+C 安全停车；--seconds 限时自停；拔线/关窗口 = 会话结束自动停车。
"""
from __future__ import annotations

import argparse
import select
import signal
import sys
import termios
import time
import tty
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from car import protocol as P  # noqa: E402
from car.rosmaster import Rosmaster  # noqa: E402

QUIT = False


def _mark_quit(signum, frame) -> None:  # noqa: ARG001
    global QUIT
    QUIT = True


signal.signal(signal.SIGTERM, _mark_quit)
signal.signal(signal.SIGINT, _mark_quit)

HELP = ("W前 S后 | A/D 原地转 | J/K 横移 | X停 C回正 | 1/2/3 速度 | L 灯 | Q 退出")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="/dev/myserial")
    ap.add_argument("--speed", type=int, default=25)
    ap.add_argument("--seconds", type=int, default=0, help="限时自停（秒），0=不限时")
    args = ap.parse_args()

    car = Rosmaster(port=args.port, car_type=P.CARTYPE_X3)
    car.start_receive()
    car.set_car_type(P.CARTYPE_X3)

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    steer = 0.0
    speed = args.speed
    light_on = False
    deadline = time.time() + args.seconds if args.seconds > 0 else None

    print("键盘遥控就绪 ——", HELP, flush=True)
    try:
        tty.setraw(fd)
        while not QUIT and (deadline is None or time.time() < deadline):
            r, _, _ = select.select([sys.stdin], [], [], 0.1)
            if not r:
                continue
            ch = sys.stdin.read(1).lower()
            if ch == "\x03":                       # Ctrl+C
                break
            if ch == "q":
                break
            if ch == "w":
                car.drive_arc(speed, steer)
                print(f"\r▶ 前进 speed={speed} steer={steer:+.0f}   ", end="", flush=True)
            elif ch == "s":
                car.drive_arc(-speed, steer)
                print(f"\r▼ 后退 speed={speed} steer={steer:+.0f}   ", end="", flush=True)
            elif ch == "a":
                steer = -45.0
                car.rotate(steer)
                print("\r⟲ 原地左转（后续行进将保持左偏）      ", end="", flush=True)
            elif ch == "d":
                steer = 45.0
                car.rotate(steer)
                print("\r⟳ 原地右转（后续行进将保持右偏）      ", end="", flush=True)
            elif ch == "j":
                car.strafe(-30)
                print("\r⇤ 横移左（麦轮）      ", end="", flush=True)
            elif ch == "k":
                car.strafe(30)
                print("\r⇥ 横移右（麦轮）      ", end="", flush=True)
            elif ch in ("x", " "):
                steer = 0.0
                car.stop_motion()
                print("\r■ 停车回正           ", end="", flush=True)
            elif ch == "c":
                steer = 0.0
                car.stop_motion()
                print("\r■ 回正并停车          ", end="", flush=True)
            elif ch in "123":
                speed = {"1": 20, "2": 30, "3": 40}[ch]
                print(f"\r速度档 → {speed}   ", end="", flush=True)
            elif ch == "l":
                light_on = not light_on
                car.set_rgb(*((255, 255, 255) if light_on else (0, 0, 0)))
                print(f"\r灯光 {'开' if light_on else '关'}      ", end="", flush=True)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        car.stop_motion()
        car.reset_car_state()
        car.close()
        print("\n[keyboard_local] 已安全停车并退出", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
