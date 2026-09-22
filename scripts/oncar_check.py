#!/usr/bin/env python3
"""上车自检：一次跑完基础项 3 的驱动wheel/舵机检查，并读回电池/编码器/姿态。

在板子或本机（接串口）运行::

    python scripts/oncar_check.py --port /dev/myserial
    python scripts/oncar_check.py --port COM5 --no-motion      # 只看串口/只读，不动

安全：默认动作幅度小(30)、每步 1 秒；`--no-motion` 时完全不动电机。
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
    ap = argparse.ArgumentParser(description="ROSMASTER R2 上车自检")
    ap.add_argument("--port", default="/dev/myserial", help="串口设备")
    ap.add_argument("--no-motion", action="store_true", help="不做电机/舵机动作")
    ap.add_argument("--speed", type=int, default=30, help="动作速度/角度(默认30)")
    args = ap.parse_args()

    show_ports()
    print(f"\n== 打开 {args.port} ==")
    try:
        car = Rosmaster(port=args.port, car_type=P.CARTYPE_R2, debug=True)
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
        step("设置车型 R2(5)", lambda: car.set_car_type(P.CARTYPE_R2))
        step("开自动上报", lambda: car.set_auto_report(True))
        step("蜂鸣器响一下", lambda: (car.beep(1), time.sleep(0.3), car.beep(0)))

        print(f"固件版本: {car.get_version()}")
        time.sleep(0.3)
        print(f"阿克曼中位角(0x30): {car.get_akm_default_angle()}（60-120，应≈前轮正前，"
              f"偏了用 tools/steer_sweep.py 调）")
        print(f"电池电压(raw): {car.get_battery_voltage()}")
        print(f"编码器(M1..M4): {car.get_motor_encoder()}")
        print(f"姿态(roll,pitch,yaw): {car.get_imu_attitude()}")

        if args.no_motion:
            print("\n--no-motion：跳过电机/舵机动作。")
        else:
            s = args.speed
            print("\n== 电机/舵机检查（注意安全，轮子离地或留出空间）==")
            step(f"M1 驱动轮正转 {s}", lambda: (car.set_motor(s, 0, 0, 0), time.sleep(1), car.set_motor(0, 0, 0, 0)))
            step(f"M2 驱动轮反转 {-s}", lambda: (car.set_motor(0, -s, 0, 0), time.sleep(1), car.set_motor(0, 0, 0, 0)))
            step("整车前进", lambda: (car.set_car_run(1, s), time.sleep(1), car.set_car_run(0, 0)))
            step("整车后退", lambda: (car.set_car_run(2, s), time.sleep(1), car.set_car_run(0, 0)))
            step(f"前轮满舵左 -{P.AKM_STEER_MAX}", lambda: (car.set_akm_steering_angle(-P.AKM_STEER_MAX), time.sleep(1.2)))
            step(f"前轮满舵右 +{P.AKM_STEER_MAX}", lambda: (car.set_akm_steering_angle(P.AKM_STEER_MAX), time.sleep(1.2)))
            step("前轮回正", lambda: (car.set_akm_steering_angle(0), time.sleep(0.3)))
            step("停车", lambda: car.stop_motion())

    print("\n自检结束。请把输出与录像存入 docs/log/。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
