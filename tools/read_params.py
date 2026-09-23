#!/usr/bin/env python3
"""车上参数直读（零动作、不跑车）：不信文档，直接问固件。

    python3 tools/read_params.py                 # 只读：版本/车型/电池/编码器/姿态/速度/电机PID
    python3 tools/read_params.py --set-type-x3   # 设车型 X3=1（写 Flash）并回读验证

⚠️ 会独占串口几秒：先 `fuser -v /dev/myserial` 确认空闲，勿干扰同学正在跑的程序。
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from car import protocol as P  # noqa: E402
from car.rosmaster import Rosmaster  # noqa: E402

CARTYPE_NAME = {P.CARTYPE_X3: "X3", P.CARTYPE_X3_PLUS: "X3_PLUS",
                P.CARTYPE_X1: "X1", P.CARTYPE_R2: "R2"}


def main() -> int:
    ap = argparse.ArgumentParser(description="固件参数直读（零动作）")
    ap.add_argument("--port", default="/dev/myserial")
    ap.add_argument("--set-type-x3", action="store_true",
                    help="设车型 X3=1（写 Flash）并回读验证")
    args = ap.parse_args()

    car = Rosmaster(port=args.port, car_type=P.CARTYPE_X3)
    car.start_receive()
    car.set_auto_report(True)
    time.sleep(0.8)
    try:
        print("== 车上实测参数（以固件应答为准）==")
        print(f"固件版本     : {car.get_version()}")
        car.request(P.FUNC_SET_CAR_TYPE)
        rep = car.wait_for("car_type", 1.2)
        ct = rep["car_type"] if rep else None
        print(f"固件车型配置 : {ct} ({CARTYPE_NAME.get(ct, '?')})")

        car.request(P.FUNC_SET_MOTOR_PID, 0x01)
        pid = car.wait_for("motor_pid", 1.2)
        print(f"电机速度 PID : {pid if pid else '未应答'}")

        print(f"电池 raw     : {car.get_battery_voltage()}  (≈{car.get_battery_voltage() / 10:.1f}V)")
        print(f"编码器 M1..M4: {car.get_motor_encoder()}")
        print(f"姿态 roll,pitch,yaw: {car.get_imu_attitude()}")
        print(f"速度 vx,vy,vz: {car.get_motion_data()}")

        if args.set_type_x3:
            print("\n-- 设车型 X3=1（0x15 验证码 0x5F，写 Flash）并回读 --")
            car.set_car_type(P.CARTYPE_X3)
            time.sleep(0.3)
            car.request(P.FUNC_SET_CAR_TYPE)
            rep = car.wait_for("car_type", 1.2)
            ct = rep["car_type"] if rep else None
            print(f"回读车型     : {ct} ({CARTYPE_NAME.get(ct, '?')})")

        # 零速 0x12 链路验证（车体不动）
        car.set_car_motion(0.0, 0.0, 0.0)
        time.sleep(0.3)
        print(f"零速指令后 vx,vy,vz = {car.get_motion_data()}（全程未发非零运动指令）")
    finally:
        car.close()          # 不发停车/复位：同学可能接着用车
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
