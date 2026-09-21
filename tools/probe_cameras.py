#!/usr/bin/env python3
"""查明谁占用了 /dev/videoX，并重试拍照（基础项 4 排障）。"""
from __future__ import annotations

import glob
import os
import time

os.environ.setdefault("OPENCV_VIDEOIO_PRIORITY_LIST", "V4L2")

import cv2

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def cmdline(pid: str) -> str:
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return f.read().replace(b"\x00", b" ").decode("utf-8", "replace").strip()
    except OSError:
        return "?"


def holders() -> dict[str, list[str]]:
    h: dict[str, list[str]] = {}
    for fd in glob.glob("/proc/[0-9]*/fd/*"):
        try:
            link = os.readlink(fd)
        except OSError:
            continue
        if link.startswith("/dev/video"):
            pid = fd.split("/")[2]
            h.setdefault(link, []).append(f"{pid}:{cmdline(pid)[:80]}")
    return h


def try_capture(dev: str):
    cap = cv2.VideoCapture(dev, cv2.CAP_V4L2)
    frame = None
    ok = False
    if cap.isOpened():
        for _ in range(8):
            ok, frame = cap.read()
            if not ok:
                frame = None
                break
            time.sleep(0.03)
    cap.release()
    return ok, frame


def main() -> int:
    os.makedirs(OUT_DIR, exist_ok=True)
    print("== /dev/video 使用者 ==")
    for dev, pids in sorted(holders().items()):
        for p in pids:
            print(f"  被占用 {dev}  <-  pid {p}")
    if not holders():
        print("  （无进程占用 fd，但设备仍可能被锁定）")

    usable = []
    for dev in ("/dev/video0", "/dev/video1"):
        ok, frame = try_capture(dev)
        if ok and frame is not None and frame.size:
            path = os.path.join(OUT_DIR, f"cam_check_{os.path.basename(dev)}.jpg")
            cv2.imwrite(path, frame)
            print(f"capture {dev}: {frame.shape[1]}x{frame.shape[0]} -> {path}")
            usable.append(dev)
        else:
            print(f"capture {dev}: 打开/读帧失败（若显示占用者则先解决）")
    print(f"\n可用: {usable or '无'}")
    return 0 if usable else 1


if __name__ == "__main__":
    raise SystemExit(main())
