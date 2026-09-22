#!/usr/bin/env python3
"""阿克曼转向标定工具（前轮悬空/车垫起时使用）。

原理（官方 APP 协议"阿克曼配置"节）：
  前轮 = 中位角(0x30, 60..120) + 偏角(0x31, ±45) 经转向连杆换算；
  中位角 = "前轮竖直向前"时的舵机角。中位偏了 → 行程不对称、一边几乎不转。
  临时修改断电失效；--save 才写 Flash（共用车，写 Flash 前先与同组确认）。

用法（在车上 ~/ZZZ 下运行）::

    python3 tools/steer_sweep.py                # 读中位角 + 满舵行程扫描
    python3 tools/steer_sweep.py --angle -45    # 打到指定偏角（Ctrl+C 回正退出）
    python3 tools/steer_sweep.py --set-middle 96          # 临时设中位（断电失效）
    python3 tools/steer_sweep.py --set-middle 96 --save   # 永久写 Flash（慎用）
    python3 tools/steer_sweep.py --find-middle  # 中位步进找正：看前轮，正了输 q
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from car import protocol as P  # noqa: E402
from car.rosmaster import Rosmaster  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="R2 阿克曼转向标定")
    ap.add_argument("--port", default="/dev/myserial")
    ap.add_argument("--angle", type=float, default=None, help="打到指定偏角(-45..45)")
    ap.add_argument("--set-middle", type=int, default=None, help="设置中位角(60..120)")
    ap.add_argument("--save", action="store_true", help="与 --set-middle 合用：写 Flash 永久保存")
    ap.add_argument("--find-middle", action="store_true", help="中位步进扫描找'轮正'")
    ap.add_argument("--step", type=int, default=3, help="--find-middle 步进(°)")
    args = ap.parse_args()

    car = Rosmaster(port=args.port, car_type=P.CARTYPE_R2)
    car.start_receive()
    car.set_car_type(P.CARTYPE_R2)
    try:
        mid = car.get_akm_default_angle()
        print(f"当前中位角(0x30) = {mid}（60..120；应≈前轮正前）")
        print(f"偏角范围(0x31) = ±{P.AKM_STEER_MAX}（左负右正）")

        if args.set_middle is not None:
            car.set_akm_default_angle(args.set_middle, forever=args.save)
            time.sleep(0.3)
            mode = "已写 Flash，断电仍有效" if args.save else "临时，断电失效"
            print(f"已设中位角 = {args.set_middle}（{mode}），读回 = {car.get_akm_default_angle()}")
            if not args.save:
                print("提示：确认轮正后加 --save 永久保存（共用车，先与同组确认）。")

        if args.find_middle:
            print("\n== 中位步进扫描：盯着前轮，'正对车头'时输 q 回车 ==")
            m = P.AKM_MIDDLE_MIN
            while m <= P.AKM_MIDDLE_MAX:
                car.set_akm_default_angle(m)
                car.set_akm_steering_angle(0)
                time.sleep(0.8)
                ans = input(f"中位 = {m:3d} ？回车=下一步，q=就这个，数字=直接跳: ").strip().lower()
                if ans == "q":
                    print(f"→ 建议：python3 tools/steer_sweep.py --set-middle {m} --save")
                    break
                if ans.isdigit():
                    m = int(ans)
                    continue
                m += args.step
            else:
                print("扫完未确认；可调 --step 重试。")

        if args.angle is not None:
            a = max(-P.AKM_STEER_MAX, min(P.AKM_STEER_MAX, int(args.angle)))
            car.set_akm_steering_angle(a)
            print(f"偏角 = {a:+d}°（Ctrl+C 回正退出）")
            while True:
                time.sleep(0.5)
        else:
            print("\n== 满舵行程扫描（看两边行程是否对称）==")
            for a, tag in ((-P.AKM_STEER_MAX, "满舵左"), (0, "回正"),
                           (P.AKM_STEER_MAX, "满舵右"), (0, "回正"),
                           (-P.AKM_STEER_MAX, "满舵左"), (0, "回正")):
                car.set_akm_steering_angle(a)
                print(f"  {tag:4s} {a:+3d}°", flush=True)
                time.sleep(1.5)
            print("完成。若两边行程不对称/回正时轮不正 → 加 --find-middle 调中位。")
    except KeyboardInterrupt:
        pass
    finally:
        car.set_akm_steering_angle(0)
        car.reset_car_state()
        car.close()
        print("已回正并退出。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
