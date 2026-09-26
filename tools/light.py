#!/usr/bin/env python3
"""灯光控制（验收演示：老师要求展示灯光开关）。

    python3 tools/light.py on            # 开灯（白色全亮）
    python3 tools/light.py off           # 关灯
    python3 tools/light.py red|green|blue|yellow|purple
    python3 tools/light.py effect 3      # 特效 0-6（0=静态）

灯亮/灭后程序退出，灯光保持（0x0F 复位或断电会关灯）。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from car import protocol as P  # noqa: E402
from car.rosmaster import Rosmaster  # noqa: E402

COLORS = {
    "on": (255, 255, 255), "white": (255, 255, 255), "off": (0, 0, 0),
    "red": (255, 0, 0), "green": (0, 255, 0), "blue": (0, 0, 255),
    "yellow": (255, 255, 0), "purple": (255, 0, 255), "cyan": (0, 255, 255),
}


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    try:
        car = Rosmaster(port="/dev/myserial", car_type=P.CARTYPE_X3)
    except Exception:  # noqa: BLE001
        print("串口被占用：面板/演示程序正在运行——请直接用面板 💡/🌑 按钮，或先停掉占串口程序")
        return 2
    try:
        act = args[0].lower()
        if act == "effect" and len(args) > 1:
            n = int(args[1])
            car.rgb_effect(n)
            print(f"特效 {n} 已设置")
        elif act in COLORS:
            car.set_rgb(*COLORS[act])
            print(f"灯光 {act} {COLORS[act]}")
        else:
            print(f"未知动作: {act}\n{__doc__}")
            return 2
    finally:
        car.close()          # 不发复位：灯光保持
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
