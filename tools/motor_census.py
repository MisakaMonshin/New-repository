#!/usr/bin/env python3
"""底盘定性普查：X3（4WD 麦轮）还是 R2（阿克曼）？逐通道点动，2 分钟出结论。

    python3 tools/motor_census.py       # 轮子离地或四周留空；全程小幅蠕动

流程：
  1) 逐个通道 M1..M4 正转 0.6s（原始 0x10 PWM，与固件车型无关），看哪个轮子转；
  2) 发 0x31 阿克曼转向 ±45（若装有转向舵机会摆动，否则无反应）；
  3) 每步记录编码器增量 → 自动打印通道↔轮位映射与判定提示。
判定：
  4 个轮都转               → X3 四驱实锤（演示基础项 3 就用本脚本前半段）；
  只 2 个轮转 + 0x31 有舵机 → R2 阿克曼；
  只 2 个轮转 + 0x31 无反应 → R2 模式固件 + 无舵机/舵机未接。
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from car import protocol as P  # noqa: E402
from car.rosmaster import Rosmaster  # noqa: E402

PWM = 30


def enc(car):
    return car.get_motor_encoder()


def main() -> int:
    car = Rosmaster(port="/dev/myserial", car_type=P.CARTYPE_R2)
    car.start_receive()
    car.set_auto_report(True)
    time.sleep(0.8)
    print(f"电池 raw = {car.get_battery_voltage()}（<110 先充电再测，否则轮子没力）")
    live = []
    try:
        for ch in range(4):
            e0 = enc(car)
            m = [0, 0, 0, 0]
            m[ch] = PWM
            print(f"=== M{ch + 1} 正转 0.6s —— 盯第 {ch + 1} 个位置的轮子，转不转？ ===", flush=True)
            car.set_motor(*m)
            time.sleep(0.6)
            car.set_motor(0, 0, 0, 0)
            time.sleep(0.5)
            d = tuple(b - a for a, b in zip(enc(car), e0))
            ok = "有轮/负载" if abs(d[ch]) > 20 else "空/无接"
            live.append(ok == "有轮/负载")
            print(f"    编码器增量={d}  → M{ch + 1} 槽：{ok}", flush=True)
            time.sleep(0.8)

        print("=== 0x31 阿克曼转向 ±45（看有没有舵机/支架在摆）===", flush=True)
        for a, tag in ((-45, "左满舵"), (45, "右满舵"), (0, "回中")):
            print(f"    {tag} {a:+d}", flush=True)
            car.set_akm_steering_angle(a)
            time.sleep(1.6)

        print("\n== 判定提示 ==")
        n = sum(live)
        print(f"有轮通道数 = {n}（{[i + 1 for i, v in enumerate(live) if v]}）")
        if n >= 4:
            print("→ X3 四驱（麦克纳姆）实锤；基础项 3『四个驱动轮』用本脚本前半段演示")
            print("→ 转向应改差速：0x11 状态 5/6（左/右旋转）或 0x12 vx+vz；车型字节改 X3=1")
        elif n == 2:
            print("→ 双驱：若刚才 0x31 时看到舵机摆 = R2 阿克曼；无反应 = 舵机未接/固件问题")
        else:
            print("→ 异常：请检查电量与接线后重测")
    except KeyboardInterrupt:
        pass
    finally:
        car.reset_car_state()
        car.close()
        print("已停车退出。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
