#!/usr/bin/env python3
"""自动寻路避障（Patrol v2）：雷达分区计数判障（吸收厂家参数口径）→ 转向绕行。

判障（参考厂家 laser_Avoidance_a1_R2 思路，独立实现，参数按官方口径）：
  前区   ±(sector_deg=20°)      计数 dist < response_dist*1.5 的点
  左/右区 20°~40° 带            同上（ResponseDist0.55m×1.5、LaserAngle40°）
  计数 > warn_count(=10) 才算该区"有障碍"（单点噪声不算）。
行为：有障碍边转边走，障碍分区组合决定左/右绕；无障碍直行；
--seconds 限时自停；SIGTERM/SIGINT 安全停车。
雷达坐标标定：--angle-offset 安装偏角、--flip 镜像（现场用纸箱标定后传入）。

    python3 car/patrol.py --dry            # 只决策不动车
    python3 car/patrol.py --seconds 45 --speed 20
"""
from __future__ import annotations

import argparse
import math
import signal
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from car import protocol as P  # noqa: E402
from car.lidar_a1 import LidarA1  # noqa: E402
from car.rosmaster import Rosmaster  # noqa: E402


def count_sector(pts, lo_deg: float, hi_deg: float, dist_m: float) -> int:
    """统计角度区间 [lo,hi) 内距离 < dist_m 的点数。deg: 0=车头，顺时针为正，范围 (-180,180]。"""
    n = 0
    for a, d in pts:
        deg = (math.degrees(a) + 180.0) % 360.0 - 180.0   # (-180,180]
        if lo_deg <= deg < hi_deg and d < dist_m:
            n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--port", default="/dev/myserial")
    ap.add_argument("--seconds", type=int, default=45, help="限时自停（秒），0=不限时")
    ap.add_argument("--speed", type=int, default=20, help="直线速度 0-100")
    ap.add_argument("--response-dist", type=float, default=0.55,
                    help="厂家口径 ResponseDist(m)，计障阈值 = ×1.5")
    ap.add_argument("--sector-deg", type=float, default=20.0, help="前区半角(°)")
    ap.add_argument("--warn-count", type=int, default=10, help="分区告警计数阈值（官方口径 >10）")
    ap.add_argument("--angular", type=float, default=35.0, help=f"绕行转向角(°)，上限 {P.AKM_STEER_MAX}")
    ap.add_argument("--steer-sign", type=float, default=1.0)
    ap.add_argument("--angle-offset", type=float, default=0.0,
                    help="雷达零点相对车头的安装偏角(°)，经标定后传入；正=雷达0°顺时针偏离车头")
    ap.add_argument("--flip", action="store_true",
                    help="雷达角方向与车左右相反时置位（镜像），现场标定后传入")
    args = ap.parse_args()
    args.angular = max(-P.AKM_STEER_MAX, min(P.AKM_STEER_MAX, args.angular))

    thresh = args.response_dist * 1.5
    half = args.sector_deg          # 前区半角
    lo, hi = half, half * 2         # 侧区带宽 = 20°..40°

    def counts(pts):
        """deg 约定：0=车头，正值=顺时针（车右侧），(-180,180]。angle-offset 补偿安装偏角。"""
        front = left = right = close = 0
        for a, d in pts:
            deg = (math.degrees(a) + 180.0) % 360.0 - 180.0
            if args.flip:
                deg = -deg
            deg -= args.angle_offset
            if deg > 180.0:
                deg -= 360.0
            elif deg <= -180.0:
                deg += 360.0
            if abs(deg) <= 70 and d < 0.25:
                close += 1                           # 急停脱险环计数
            if d >= thresh:
                continue
            if abs(deg) <= half:
                front += 1
            elif hi >= deg > lo:        # 头右带 → 右区
                right += 1
            elif -hi <= deg < -lo:      # 头左带 → 左区
                left += 1
        return front, left, right, close

    QUIT = False
    signal.signal(signal.SIGTERM, lambda *_: globals().__setitem__("QUIT", True))
    signal.signal(signal.SIGINT, lambda *_: globals().__setitem__("QUIT", True))

    lidar = LidarA1(LidarA1.find_port() or "/dev/rplidar")
    lidar.start()
    car = None if args.dry else Rosmaster(port=args.port, car_type=P.CARTYPE_X3)
    if car:
        car.start_receive()
        car.set_car_type(P.CARTYPE_X3)

    deadline = time.time() + args.seconds if args.seconds > 0 else None
    HOLD = {"dir": 0, "until": 0.0}    # 绕行方向保持 1.5s（防左右摇摆：摇摆净转角≈0=直怼目标）
    STUCK = {"since": 0.0}             # 前方持续堵起点
    ESC = {"on": False, "until": 0.0}  # 倒车脱困状态
    AVOID = {"dir": 0, "until": 0.0}   # 失败方向记忆：脱困后 6s 内不再往刚撞过的方向绕
    print(f"[patrol] thresh={thresh:.2f}m 区半角={args.sector_deg}° 计数>{args.warn_count} 触发"
          f" 绕行角≤{args.angular:.0f}° flip={args.flip} offset={args.angle_offset:.0f}°", flush=True)
    try:
        while not QUIT and (deadline is None or time.time() < deadline):
            time.sleep(0.05)
            pts = lidar.latest_frame()
            if len(pts) < 60:
                continue
            front, left, right, close = counts(pts)
            warn_f = front > args.warn_count
            warn_l = left > args.warn_count
            warn_r = right > args.warn_count

            # 急停脱险环（最高优先）：±70° 内 <0.25m 近障 → 倒车+甩头，贴身前脱离
            if close >= 3:
                if car:
                    car.drive_arc(-max(10, args.speed // 2), (HOLD["dir"] or 1) * args.angular)
                print(f"近障 {close} 点(<0.25m) → 急停倒车脱险", flush=True)
                HOLD["dir"] = 0
                STUCK["since"] = time.time()
                time.sleep(0.05)
                continue
            steer = 0
            rev = False
            # 转向约定：负=左、正=右（X3 差速旋转；现场反向用 --steer-sign 翻转）
            if warn_f and warn_l and warn_r:
                # 三面堵：向障碍计数少侧坚决绕；两侧相当 → 倒车改道（不抖着猜）
                if left < right:
                    steer, act = -args.angular, f"全堵 → 左绕（L{left}<R{right}）"
                elif right < left:
                    steer, act = args.angular, f"全堵 → 右绕（R{right}<L{left}）"
                else:
                    rev, act = True, "全堵且两侧相当 → 倒车改道"
            elif warn_f and not warn_l and warn_r:
                steer, act = -args.angular, "前+右 堵 → 左转"
            elif warn_f and warn_l and not warn_r:
                steer, act = args.angular, "前+左 堵 → 右转"
            elif warn_f:
                steer, act = -args.angular, "正前方堵 → 左转"
            elif warn_l and warn_r:
                steer, act = args.angular, "两侧堵 → 右转"
            elif warn_l:
                steer, act = args.angular, "左侧近 → 微右转"
            elif warn_r:
                steer, act = -args.angular, "右侧近 → 微左转"
            else:
                steer, act = 0, "畅通 → 直行"

            now = time.time()
            if rev:                                   # 三面堵且两侧相当：倒车改道
                if car:
                    car.drive_arc(-max(10, args.speed // 2), 0)
                print(f"计障 F{front} L{left} R{right} | {act}", flush=True)
                HOLD["dir"] = 0
                STUCK["since"] = 0.0
                time.sleep(0.05)
                continue
            if not warn_f:
                HOLD["dir"] = 0
                STUCK["since"] = 0.0
                ESC["on"] = False
            elif not STUCK["since"]:
                STUCK["since"] = now

            # 卡住脱困：前方持续堵 >4s → 倒车+反打 0.8s（防怼着障碍硬磨）
            if warn_f and STUCK["since"] and now - STUCK["since"] > 4.0:
                if not ESC["on"]:
                    ESC["on"], ESC["until"] = True, now + 1.0
                    AVOID["dir"] = HOLD["dir"] or 1     # 记录失败方向
                    AVOID["until"] = now + 6.0
                if now < ESC["until"]:
                    if car:
                        car.drive_arc(-max(10, args.speed // 2), (HOLD["dir"] or 1) * args.angular)
                    print(f"计障 F{front} L{left} R{right} | 卡住 → 倒车脱困", flush=True)
                    time.sleep(0.05)
                    continue
                ESC["on"] = False
                STUCK["since"] = now
                HOLD["dir"] = 0

            # 决策保持 1.5s：保持原绕行方向防摇摆；但避让侧出现障碍→立即换向（防绕进桌边）
            if steer != 0:
                hold_side_blocked = (HOLD["dir"] < 0 and warn_l) or (HOLD["dir"] > 0 and warn_r)
                if (HOLD["dir"] and now < HOLD["until"] and steer * HOLD["dir"] < 0
                        and not hold_side_blocked):
                    steer = HOLD["dir"] * abs(steer)
                    act = f"保持原绕行方向（防摇摆）{steer:+.0f}°"
                else:
                    if hold_side_blocked and HOLD["dir"] and steer * HOLD["dir"] < 0:
                        act += "（避让侧出现障碍→立即换向）"
                    HOLD["dir"] = 1 if steer > 0 else -1
                    HOLD["until"] = now + (2.5 if "全堵" in act else 1.5)

            # 失败方向记忆：刚脱困过 6s 内不再往同方向绕（防 右转→撞→倒车→再右转 死循环）
            if (steer != 0 and AVOID["dir"] and now < AVOID["until"]
                    and steer * AVOID["dir"] > 0):
                if (AVOID["dir"] > 0 and not warn_l) or (AVOID["dir"] < 0 and not warn_r):
                    steer = -steer
                    act = f"失败方向记忆→改绕另一边 {steer:+.0f}°"   # 全堵绕行更坚决

            if car:
                want = args.speed if abs(steer) < 1 else max(10, args.speed // 2)
                car.drive_arc(want, steer * args.steer_sign)   # X3 差速：单条 0x12 行进+转向
            f, l, r = "--", "--", "--"
            if front:
                f = str(front)
            if left:
                l = str(left)
            if right:
                r = str(right)
            print(f"计障 F{f} L{l} R{r} | steer={steer:+.0f}° {act}", flush=True)
    finally:
        if car:
            car.reset_car_state()
            car.close()
        lidar.stop()
        print("\n[patrol] 已安全停车并退出", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
