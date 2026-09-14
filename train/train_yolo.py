#!/usr/bin/env python3
"""YOLO 训练骨架（可选路径）。需在 Linux + GPU/NPU 环境安装 ultralytics 后运行。

本机（Windows, Python 3.14）一般不用于训练；此文件用于记录流程、留作报告素材。
官方推荐优先走 EdgeAndRobotics 的重训练样例（见 docs/retrain_plan.md）。
"""
from __future__ import annotations

import argparse


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/dataset.yaml", help="YOLO 数据集配置")
    ap.add_argument("--weights", default="yolov8n.pt", help="预训练权重")
    ap.add_argument("--epochs", type=int, default=100)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--project", default="runs/train")
    args = ap.parse_args()

    try:
        from ultralytics import YOLO
    except Exception as exc:  # noqa: BLE001
        print("未安装 ultralytics（请在 Linux 训练环境安装）:", exc)
        return 2

    model = YOLO(args.weights)
    model.train(data=args.data, epochs=args.epochs, imgsz=args.imgsz, project=args.project)
    metrics = model.val()
    print("mAP50:", getattr(metrics.box, "map50", None))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
