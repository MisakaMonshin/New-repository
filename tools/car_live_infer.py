#!/usr/bin/env python3
"""车上实时推理（基础项 6）：/dev/video0 + 车上 yolov5s.pt，纯 CPU、无界面。"""
from __future__ import annotations

import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")   # 无显示环境防 Qt 崩溃

import argparse

import cv2
import torch

sys.path.insert(0, "/home/pi/yolov5-master")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=30)
    ap.add_argument("--imgsz", type=int, default=320)
    ap.add_argument("--conf", type=float, default=0.40)
    args = ap.parse_args()

    print("加载 yolov5（本地源码, source=local）...", flush=True)
    model = torch.hub.load("/home/pi/yolov5-master", "custom",
                           path="/home/pi/yolov5-master/yolov5s.pt", source="local")
    model.conf = args.conf

    cap = cv2.VideoCapture("/dev/video0", cv2.CAP_V4L2)
    if not cap.isOpened():
        print("相机打开失败")
        return 2
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    frame = None
    for _ in range(8):
        ok, frame = cap.read()
        if not ok:
            frame = None
    if frame is None:
        print("相机读帧失败")
        return 2

    # 预热
    _ = model(frame, size=args.imgsz)

    t0 = time.time()
    for i in range(args.frames):
        ok, frame = cap.read()
        if not ok:
            break
        _ = model(frame, size=args.imgsz)
    elapsed = time.time() - t0

    # 最后保存一张带标注的
    results = model(frame, size=args.imgsz)
    results.render()
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "live_infer.jpg")
    cv2.imwrite(path, frame)
    cap.release()

    fps = args.frames / max(elapsed, 1e-6)
    print(f"实时推理 {args.frames} 帧：平均 {fps:.2f} FPS（imgsz={args.imgsz}，CPU）")
    print(f"末帧检测：", results.pandas().xyxy[0].name.unique())
    print("标注图:", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
