#!/usr/bin/env python3
"""上车自检：基础项 3『四个驱动轮可单独正反转』+ 车体运动 + 遥测（X3 麦轮四驱）。

在板子或本机（接串口）运行::

    python3 scripts/oncar_check.py --port /dev/myserial
    python3 scripts/oncar_check.py --port COM5 --no-motion      # 只读遥测，不动

安全：默认动作幅度小(30)、每步约 0.8s；`--no-motion` 完全不动电机。
"""
from __future__ import annotations

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from car import protocol as P  # noqa: E402
from car.rosmaster import Rosmaster  # noqa: E402

try:
    from serial.tools import list_ports
except Exception:  # noqa: BLE001
    list_ports = None


def show_ports() -> None:
    print("== 可用串口 ==")
    if list_ports is None:
        print("  (未安装 pyserial.tools)")
        return
    for p in list_ports.comports():
        print(f"  {p.device:12s} {p.description}")


def main() -> int:
    ap = argparse.ArgumentParser(description="ROSMASTER X3 上车自检")
    ap.add_argument("--port", default="/dev/myserial", help="串口设备")
    ap.add_argument("--no-motion", action="store_true", help="不做电机动作")
    ap.add_argument("--speed", type=int, default=30, help="动作幅度(默认30)")
    args = ap.parse_args()

    show_ports()
    print(f"\n== 打开 {args.port} ==")
    try:
        car = Rosmaster(port=args.port, car_type=P.CARTYPE_X3, debug=True)
    except Exception as exc:  # noqa: BLE001
        print(f"打开失败: {exc}")
        return 2

    def step(name: str, fn) -> None:
        try:
            fn()
            print(f"[PASS] {name}")
        except Exception as exc:  # noqa: BLE001
            print(f"[FAIL] {name}: {exc!r}")

    with car:
        step("启动接收线程", lambda: car.start_receive())
        step("设置车型 X3(1)", lambda: car.set_car_type(P.CARTYPE_X3))
        step("开自动上报", lambda: car.set_auto_report(True))
        step("蜂鸣器响一下", lambda: (car.beep(1), time.sleep(0.3), car.beep(0)))

        print(f"固件版本: {car.get_version()}")
        time.sleep(0.3)
        print(f"电池电压(raw): {car.get_battery_voltage()}")
        print(f"编码器(M1..M4): {car.get_motor_encoder()}")
        print(f"姿态(roll,pitch,yaw): {car.get_imu_attitude()}")

        if args.no_motion:
            print("\n--no-motion：跳过电机动作。")
        else:
            s = args.speed
            print("\n== 驱动轮检查（基础项 3：四个驱动轮单独正反转，轮子离地或留空）==")

            def pulse(ch: int) -> None:
                m = [0, 0, 0, 0]
                m[ch] = s
                car.set_motor(*m)
                time.sleep(0.8)
                car.set_motor(0, 0, 0, 0)
                time.sleep(0.3)
                m[ch] = -s
                car.set_motor(*m)
                time.sleep(0.8)
                car.set_motor(0, 0, 0, 0)

            for ch in range(4):
                step(f"M{ch + 1} 驱动轮正转/反转 ±{s}", lambda ch=ch: pulse(ch))

            print("\n== 车体运动（X3 麦轮：差速转向 + 横移）==")
            step("整车前进/后退", lambda: (car.drive_arc(s, 0), time.sleep(1),
                                         car.drive_arc(-s, 0), time.sleep(1), car.stop_motion()))
            step("原地左旋/右旋", lambda: (car.rotate(-s), time.sleep(0.8),
                                        car.rotate(s), time.sleep(0.8), car.stop_motion()))
            step("横移左/右（麦轮专属）", lambda: (car.strafe(-s), time.sleep(0.8),
                                             car.strafe(s), time.sleep(0.8), car.stop_motion()))
            step("停车", lambda: car.stop_motion())

        time.sleep(0.4)
        print(f"\n编码器复读(M1..M4): {car.get_motor_encoder()}")

    print("\n自检结束。请把输出与录像存入 docs/log/。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
