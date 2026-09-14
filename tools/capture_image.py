#!/usr/bin/env python3
"""抓取一张图片存盘（基础项 4 自测）。

用法::

    python tools/capture_image.py --source 0 --out data/raw/cam_check.jpg
    python tools/capture_image.py --source video.mp4 --out data/raw/frame.jpg
"""
from __future__ import annotations

import argparse
import os
import sys
import time

import cv2


def open_source(source: str) -> cv2.VideoCapture:
    return cv2.VideoCapture(int(source) if source.isdigit() else source)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="0", help="摄像头索引或视频/图片路径")
    ap.add_argument("--out", default="data/raw/cam_check.jpg")
    ap.add_argument("--warmup", type=int, default=10, help="预热帧数")
    args = ap.parse_args()

    cap = open_source(args.source)
    if not cap.isOpened():
        print(f"无法打开源: {args.source}")
        return 2

    frame = None
    for _ in range(max(1, args.warmup)):
        ok, frame = cap.read()
        time.sleep(0.03)
    cap.release()

    if frame is None:
        print("读帧失败")
        return 2

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    ok = cv2.imwrite(args.out, frame)
    print(f"{'已保存' if ok else '保存失败'}: {args.out}  分辨率={frame.shape[1]}x{frame.shape[0]}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
