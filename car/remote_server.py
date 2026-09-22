#!/usr/bin/env python3
"""车端 UDP 遥控服务（自写，加分项配套）。

监听 UDP 9999，收到单字符指令驱动底盘：
  F 前进 / B 后退 / S 停车 / L 左转角 / R 右转角 / C 转向回正 /
  A 加速(+速度值走帧模式) / D 打印遥测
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
STEER_DEG = P.AKM_STEER_MAX   # 左右打角幅度（±45 满舵）
LAST_STEER = {"on": False, "deg": 0}


def main() -> int:
    car = Rosmaster(port="/dev/myserial", car_type=P.CARTYPE_R2)
    car.start_receive()
    car.set_car_type(P.CARTYPE_R2)
    car.set_auto_report(True)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", PORT))
    print(f"[remote_server] listening UDP :{PORT}", flush=True)

    def handle(cmd: str) -> None:
        if cmd == "F":
            car.set_car_run(1, 25)
            if LAST_STEER["on"]:
                car.set_akm_steering_angle(LAST_STEER["deg"], ctrl_car=True)  # 防止运动指令覆盖转向
        elif cmd == "B":
            car.set_car_run(2, 25)
            if LAST_STEER["on"]:
                car.set_akm_steering_angle(LAST_STEER["deg"], ctrl_car=True)
        elif cmd == "S":
            car.set_car_run(0, 0)
            car.set_akm_steering_angle(0)
        elif cmd == "L":
            LAST_STEER["on"] = True
            LAST_STEER["deg"] = -STEER_DEG
            car.set_akm_steering_angle(-STEER_DEG)   # 协议 ±45 满舵（此前 ±20 太小不灵敏）
        elif cmd == "R":
            LAST_STEER["on"] = True
            LAST_STEER["deg"] = STEER_DEG
            car.set_akm_steering_angle(STEER_DEG)
        elif cmd == "C":
            car.set_akm_steering_angle(0)
            LAST_STEER["on"] = False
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
