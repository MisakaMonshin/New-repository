#!/usr/bin/env python3
"""报告图表生成器：实测数据 → PNG 图表 + CSV 数据存档（报告 §三 引用）。

    python tools/report_figs.py     → docs/report/figs/*.png + docs/report/figdata/*.csv

数据来源：2026-09-21~23 实测（跟随/灯光/避障/编码器/电量/雷达标定），转录自实测日志。
"""
from __future__ import annotations

import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIGS = os.path.join(ROOT, "docs", "report", "figs")
DATA = os.path.join(ROOT, "docs", "report", "figdata")
os.makedirs(FIGS, exist_ok=True)
os.makedirs(DATA, exist_ok=True)


def save_csv(name: str, header: str, rows) -> None:
    with open(os.path.join(DATA, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header.split(","))
        w.writerows(rows)


def fig(name: str):
    plt.figure(figsize=(7.2, 4.0))
    return lambda dpi=130: (plt.tight_layout(),
                            plt.savefig(os.path.join(FIGS, name), dpi=dpi),
                            plt.close())


# ============ 实测数据（2026-09-21~23） ============
# 跟随人：回归 v2 轮（身高占比 height、归一化偏差 err），2.3FPS 采样
FOLLOW = [
    (0.764, 0.18), (0.757, 0.19), (0.751, 0.17), (0.766, 0.10), (0.762, 0.11),
    (0.762, 0.11), (0.765, 0.25), (0.764, 0.33), (0.763, 0.31), (0.757, 0.30),
    (0.756, 0.29), (0.790, 0.30), (0.804, 0.26), (0.797, 0.29), (0.776, 0.30),
    (0.744, 0.26), (0.741, 0.27), (0.740, 0.22), (0.753, 0.18), (0.700, 0.09),
    (0.798, 0.29),
]
# 灯光跟随：成功轮（光斑面积占比 area、偏差 err），~15FPS 采样
LIGHT = [
    (0.0309, 0.04), (0.0344, 0.04), (0.0342, 0.04), (0.0346, 0.02), (0.0350, 0.01),
    (0.0352, 0.01), (0.0354, 0.00), (0.0358, 0.00), (0.0356, -0.01), (0.0357, -0.01),
    (0.0356, -0.02), (0.0351, -0.03), (0.0339, -0.04), (0.0346, -0.03), (0.0337, -0.03),
    (0.0335, -0.04), (0.0321, -0.05), (0.0322, -0.05), (0.0316, -0.06), (0.0280, -0.07),
]
# 编码器阶跃响应：前进/后退各 0.2s 步进的累计增量（M1..M4）
ENC_T = [0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0]
ENC = {  # 通道 → 累计计数（前 5 点前进，后 5 点后退回程）
    "M1": [0, 1, 1, 4, 49, 146, 146, 146, 114, 7],
    "M2": [13, 61, 196, 345, 564, 721, 676, 543, 357, 97],
    "M3": [0, 2, 33, 112, 203, 293, 292, 291, 291, 291],
    "M4": [6, 20, 112, 252, 472, 641, 636, 565, 420, 173],
}
# 避障 v4 自由跑：决策分布与关键事件（45s，~900 决策周期）
PATROL_ACT = [("左转", 261), ("直行", 134), ("急停脱险", 130), ("右转", 78),
              ("微左", 39), ("微右", 16), ("倒车改道", 8), ("换向", 9)]
PATROL_EVT = [("防摇摆保持", 34), ("避让侧换向", 9), ("急停脱险", 130),
              ("卡住脱困", 8), ("畅通直行", 134)]
# 电量全程（raw，门槛：110 及格 / 120 满血）
BATTERY = [104, 106, 108, 110, 111, 117]
BATT_X = ["09-22夜", "09-22夜", "09-23午", "09-23午", "09-23午", "09-23下午"]
# 雷达标定极坐标：白箱 0.90m 于正前（12 扇区 min/max/点数）
LIDAR = [(-165, 1.23, 3.93, 6), (-135, 1.22, 1.24, 3), (-105, 0.54, 0.58, 19),
         (-75, 0.55, 0.62, 18), (-45, 1.20, 2.33, 6), (-15, 0.90, 3.85, 11),
         (15, 0.90, 7.09, 9), (45, 1.20, 1.30, 4), (75, 0.54, 3.15, 18),
         (105, 0.54, 0.65, 22), (135, 0.66, 2.20, 2), (165, 2.55, 8.78, 3)]
# 验收达成度（0-100）
DONE = [("基础1 硬件", 100), ("基础2 远程", 95), ("基础3 四轮", 100), ("基础4 相机", 100),
        ("基础5 遥控", 100), ("基础6 三任务", 100), ("创新 避障", 95),
        ("创新 灯光/跟随", 100), ("报告 数据", 85)]

save_csv("follow_person.csv", "height,err", FOLLOW)
save_csv("follow_light.csv", "area,err", LIGHT)
save_csv("encoder_step.csv", "t,M1,M2,M3,M4",
         [(ENC_T[i], ENC["M1"][i], ENC["M2"][i], ENC["M3"][i], ENC["M4"][i])
          for i in range(10)])
save_csv("patrol_v4.csv", "item,count", PATROL_ACT)
save_csv("battery.csv", "time,raw", list(zip(BATT_X, BATTERY)))
save_csv("lidar_polar.csv", "deg_center,dmin,dmax,n", LIDAR)

# ============ 图 6 验收达成度 ============
done = fig("fig6_overview.png")
ys = list(range(len(DONE)))[::-1]
plt.barh(ys, [v for _, v in DONE], color=["#2a9d8f" if v >= 100 else "#e9c46a" for _, v in DONE])
plt.yticks(ys, [k for k, _ in DONE])
plt.xlim(80, 102)
plt.xlabel("达成度 %")
plt.title("验收项目达成度（截至 2026-09-23 实测）")
done()

# ============ 图 7 跟随人：身高/偏差 ============
f = fig("fig7_follow_person.png")
x = list(range(len(FOLLOW)))
plt.plot(x, [h for h, _ in FOLLOW], "o-", label="身高占比 height")
plt.plot(x, [e for _, e in FOLLOW], "s-", label="横向偏差 err")
plt.axhline(0.75, color="r", ls="--", lw=1, label="贴近停车阈值 0.75")
plt.axhline(0, color="gray", lw=0.6)
plt.xlabel("帧（~2.3FPS）"); plt.ylabel("归一化值")
plt.title("物体跟随：目标锁定与贴近停车（回归 v2 实测）")
plt.legend(loc="best", fontsize=8)
f()

# ============ 图 8 灯光跟随 ============
f = fig("fig8_follow_light.png")
x = list(range(len(LIGHT)))
plt.plot(x, [a for a, _ in LIGHT], "o-", label="光斑面积占比 area")
plt.plot(x, [e for _, e in LIGHT], "s-", label="横向偏差 err")
plt.axhline(0.15, color="r", ls="--", lw=1, label="贴近阈值 0.15")
plt.xlabel("帧（~15FPS）"); plt.ylabel("归一化值")
plt.title("灯光跟随：亮斑追踪（手机手电，~1.5-2m）")
plt.legend(loc="best", fontsize=8)
f()

# ============ 图 9 避障决策分布 ============
f = fig("fig9_patrol_decisions.png")
xs = [k for k, _ in PATROL_ACT]; ys = [v for _, v in PATROL_ACT]
plt.bar(xs, ys, color="#264653")
for i, v in enumerate(ys):
    plt.text(i, v + 4, str(v), ha="center", fontsize=9)
plt.ylabel("决策周期数（45s）")
plt.title("避障巡逻 v4：决策分布（全程零接触）")
f()

# ============ 图 10 编码器阶跃 ============
f = fig("fig10_encoder.png")
for ch, vals in ENC.items():
    plt.plot(ENC_T, vals, "o-", label=ch)
plt.axvline(1.1, color="gray", ls=":", lw=1)
plt.text(0.55, 700, "前进", ha="center"); plt.text(1.55, 700, "后退", ha="center")
plt.xlabel("时间 (s)"); plt.ylabel("累计脉冲")
plt.title("四通道编码器阶跃响应（0.2s 采样）")
plt.legend(fontsize=8)
f()

# ============ 图 11 电量趋势 ============
f = fig("fig11_battery.png")
plt.plot(BATT_X, BATTERY, "o-", color="#e76f51")
plt.axhline(110, color="r", ls="--", lw=1, label="演示门槛 110")
plt.axhline(120, color="g", ls="--", lw=1, label="满血线 120")
plt.ylim(100, 125); plt.ylabel("电池 raw（≈0.1V）")
plt.title("电池电压全程记录（低电量曾致假故障）")
plt.legend(fontsize=8)
f()

# ============ 图 12 雷达标定极坐标 ============
plt.figure(figsize=(6.2, 6.2))
ax = plt.subplot(111, projection="polar")
for deg, dmin, dmax, n in LIDAR:
    th = (deg + 90) * 3.14159265 / 180.0      # 0° 朝上（车头）
    ax.bar(th, dmax - dmin if dmax > dmin else 0.05, width=0.45,
           bottom=dmin, alpha=0.65,
           color="#e9c46a" if dmin < 1.0 else "#2a9d8f")
    ax.text(th, dmax + 0.4, f"{n}", ha="center", fontsize=8)
ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)
ax.set_title("雷达 12 扇区实测（黄=箱 0.90m 于正前；数字=回波点数）", va="bottom", fontsize=10)
plt.tight_layout()
plt.savefig(os.path.join(FIGS, "fig12_lidar_polar.png"), dpi=130)
plt.close()

# ============ 图 13 雷达解析 4 倍误差修正 ============
f = fig("fig13_lidar_fix.png")
plt.bar(["旧解析（distance 直读当 mm）", "官方 Q2 换算（÷4）"],
        [41.34, 10.335], color=["#e76f51", "#2a9d8f"], width=0.5)
plt.axhline(12, color="r", ls="--", lw=1, label="A1 量程上限 12m")
for i, v in enumerate([41.34, 10.335]):
    plt.text(i, v + 1, f"{v:.2f}m", ha="center", fontsize=10)
plt.ylabel("同帧回波解析距离 (m)")
plt.title("雷达解析修正：同一原始值 41340(Q2) 的两种解读")
plt.legend(fontsize=8)
f()

print("已生成：")
for n in sorted(os.listdir(FIGS)):
    print("  figs/", n)
for n in sorted(os.listdir(DATA)):
    print("  figdata/", n)
