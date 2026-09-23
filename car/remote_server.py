#!/usr/bin/env python3
"""车端 UDP 遥控服务（自写，加分项配套）。

监听 UDP 9999，收到单字符指令驱动底盘（X3 麦轮差速）：
  F 前进 / B 后退 / S 停车 / L 原地左转 / R 原地右转 /
  J 横移左 / K 横移右（麦轮专属）/ C 回正停车 / D 打印遥测
以 ``nohup`` 常驻亦可：

    cd ~/ZZZ && nohup python3 car/remote_server.py >/tmp/remote.log 2>&1 &
"""
from __future__ import annotations

import socket
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from car import protocol as P  # noqa: E402
from car.rosmaster import Rosmaster  # noqa: E402

PORT = 9999
STEER_DEG = P.AKM_STEER_MAX   # 左右转向强度（±45）
LAST_STEER = {"deg": 0.0}


def main() -> int:
    car = Rosmaster(port="/dev/myserial", car_type=P.CARTYPE_X3)
    car.start_receive()
    car.set_car_type(P.CARTYPE_X3)
    car.set_auto_report(True)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", PORT))
    print(f"[remote_server] listening UDP :{PORT}", flush=True)

    def handle(cmd: str) -> None:
        if cmd == "F":
            car.drive_arc(25, LAST_STEER["deg"])
        elif cmd == "B":
            car.drive_arc(-25, LAST_STEER["deg"])
        elif cmd == "S":
            LAST_STEER["deg"] = 0
            car.stop_motion()
        elif cmd == "L":
            LAST_STEER["deg"] = -STEER_DEG
            car.rotate(LAST_STEER["deg"])      # 原地左转（持续到下一条指令）
        elif cmd == "R":
            LAST_STEER["deg"] = STEER_DEG
            car.rotate(LAST_STEER["deg"])      # 原地右转
        elif cmd == "J":
            car.strafe(-30)                    # 麦轮横移：左（X3 专属，创新点演示）
        elif cmd == "K":
            car.strafe(30)                     # 麦轮横移：右
        elif cmd == "C":
            LAST_STEER["deg"] = 0
            car.stop_motion()
        elif cmd == "D":
            car.get_version()
            print(f"[remote] vx,vy,vz={car.get_motion_data()} batt={car.get_battery_voltage()} "
                  f"enc={car.get_motor_encoder()}", flush=True)

    try:
        while True:
            data, addr = sock.recvfrom(16)
            cmd = data.decode("utf-8", "ignore").strip().upper()[:1]
            if cmd == "Q":
                car.set_car_run(0, 0)
                car.reset_car_state()
                print("[remote_server] Q -> safe stop, exit", flush=True)
                break
            if not cmd:
                continue
            handle(cmd)
            print(f"[remote {addr}] {cmd}", flush=True)
    except KeyboardInterrupt:
        car.reset_car_state()
    finally:
        car.reset_car_state()
        car.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
