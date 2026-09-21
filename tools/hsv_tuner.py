#!/usr/bin/env python3
"""HSV 阈值标定工具（巡线用，PC 本机跑，带滑动条）。

用法::

    .\.venv\Scripts\python.exe tools\hsv_tuner.py --image data\raw\line_sample.jpg

- 拖动滑块，实时看掩膜/叠加效果（黑线/白线/红线/黄线初值可换）；
- 按 ``s`` 把当前阈值写入 ``data/hsv_thresholds.json``（随脚本目录）；
- 按 Esc 退出。
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent

PRESETS = {
    "black": ((0, 0, 0), (180, 255, 80)),
    "red": ((0, 80, 80), (10, 255, 255)),
    "white": ((0, 0, 200), (180, 60, 255)),
    "yellow": ((20, 80, 80), (35, 255, 255)),
}


def make_window(img):
    names = ["Hmin", "Hmax", "Smin", "Smax", "Vmin", "Vmax"]
    lower, upper = PRESETS["black"]
    init = [lower[0], upper[0], lower[1], upper[1], lower[2], upper[2]]
    cv2.namedWindow("tuner", cv2.WINDOW_NORMAL)
    for name, val in zip(names, init):
        cv2.createTrackbar(name, "tuner", val, 255, lambda x: None)


def read_trackbars():
    vals = [cv2.getTrackbarPos(n, "tuner") for n in ("Hmin", "Hmax", "Smin", "Smax", "Vmin", "Vmax")]
    return (vals[0], vals[2], vals[4]), (vals[1], vals[3], vals[5])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--save", default=str(ROOT / "data" / "hsv_thresholds.json"))
    args = ap.parse_args()

    img = cv2.imread(args.image)
    if img is None:
        print("读不到图片:", args.image)
        return 1
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    make_window(img)
    print("拖动滑块调试，s=保存阈值，Esc=退出")

    while True:
        lo = (cv2.getTrackbarPos("Hmin", "tuner"), cv2.getTrackbarPos("Smin", "tuner"),
              cv2.getTrackbarPos("Vmin", "tuner"))
        hi = (cv2.getTrackbarPos("Hmax", "tuner"), cv2.getTrackbarPos("Smax", "tuner"),
              cv2.getTrackbarPos("Vmax", "tuner"))
        mask = cv2.inRange(hsv, np.array(lo, np.uint8), np.array(hi, np.uint8))
        kernel = np.ones((5, 5), np.uint8)
        mask2 = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        vis = img.copy()
        vis[mask2 > 0] = (0, 0, 255)

        m = cv2.moments(mask2, binaryImage=True)
        if m["m00"] > 1e-6:
            cx = int(m["m10"] / m["m00"])
            cv2.line(vis, (cx, 0), (cx, vis.shape[0]), (0, 255, 0), 2)
        cv2.imshow("tuner", np.vstack([mask2, vis]))
        cv2.imshow("origin", img)
        k = cv2.waitKey(30) & 0xFF
        if k == 27:  # Esc
            break
        if k == ord("s"):
            path = Path(args.save)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"lower": lo, "upper": hi}, ensure_ascii=False, indent=2),
                            encoding="utf-8")
            print("阈值已保存:", path)
    cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
