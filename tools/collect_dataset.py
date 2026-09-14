#!/usr/bin/env python3
"""按"六要素"批量采集训练数据（冲优 A 用）。

命名：``{prefix}_{tag}_{序号:05d}.jpg``，便于按要素统计与复查。
用法::

    # 摄像头，每 0.3s 存一帧，共 500 张
    python tools/collect_dataset.py --source 0 --out data/raw \
        --tag "light0_posC_angS_clrWhite" --interval 0.3 --count 500

    # 从已有视频抽帧
    python tools/collect_dataset.py --source run.mp4 --out data/raw \
        --tag "light1_posL_angStraight" --interval 0.2 --count 300
"""
from __future__ import annotations

import argparse
import os
import time

import cv2

import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="0", help="摄像头索引或视频文件路径")
    ap.add_argument("--out", default="data/raw")
    ap.add_argument("--tag", default="sample", help="要素标签，建议六要素下划线拼接")
    ap.add_argument("--prefix", default="img")
    ap.add_argument("--interval", type=float, default=0.3, help="抽帧间隔秒")
    ap.add_argument("--count", type=int, default=500, help="目标张数")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    cap = cv2.VideoCapture(int(args.source) if args.source.isdigit() else args.source)
    if not cap.isOpened():
        print(f"无法打开源: {args.source}")
        return 2

    saved = 0
    last = 0.0
    try:
        while saved < args.count:
            ok, frame = cap.read()
            if not ok:
                print("读帧结束/失败")
                break
            now = time.time()
            if now - last < args.interval:
                continue
            last = now
            path = os.path.join(args.out, f"{args.prefix}_{args.tag}_{saved:05d}.jpg")
            cv2.imwrite(path, frame)
            saved += 1
            if saved % 50 == 0:
                print(f"已保存 {saved}/{args.count}")
    except KeyboardInterrupt:
        print("手动中断")
    finally:
        cap.release()

    print(f"完成：{saved} 张 → {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
