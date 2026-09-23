#!/usr/bin/env python3
"""车端摄像头 MJPEG 实时画面服务：PC 浏览器打开 http://<车IP>:8081 即看。

    python3 tools/cam_stream.py [--port 8081] [--source /dev/video0]

前置：`pkill -f rosmaster_main.py` 释放相机。停止：`pkill -f cam_stream.py`。
⚠️ 运行期间相机被占用——跑跟随/采集前先停掉本服务。
"""
from __future__ import annotations

import argparse
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import cv2  # noqa: E402

PAGE = (b"<!doctype html><meta charset=utf-8><title>R2 Camera</title>"
        b"<style>body{margin:0;background:#111;text-align:center}"
        b"img{max-width:100vw;max-height:100vh}</style><img src='/stream'>")

BOUNDARY = b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8081)
    ap.add_argument("--source", default="/dev/video0")
    ap.add_argument("--width", type=int, default=640)
    ap.add_argument("--height", type=int, default=480)
    ap.add_argument("--quality", type=int, default=80)
    args = ap.parse_args()

    cap = cv2.VideoCapture(args.source, cv2.CAP_V4L2)   # 强制 V4L2，避开 Orbbec 插件劫持
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
    if not cap.isOpened():
        print("相机打开失败：先 pkill -f rosmaster_main.py，或用 --source 指定设备")
        return 2
    for _ in range(8):
        cap.read()

    state = {"frame": None, "n": 0}

    def grab() -> None:
        while True:
            ok, f = cap.read()
            if ok:
                state["frame"] = f
                state["n"] += 1
            else:
                time.sleep(0.02)

    threading.Thread(target=grab, daemon=True).start()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *k):  # noqa: ARG002
            pass

        def do_GET(self) -> None:  # noqa: N802
            if self.path in ("/", "/index.html"):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(PAGE)
                return
            if self.path == "/stream":
                self.send_response(200)
                self.send_header("Content-Type",
                                 "multipart/x-mixed-replace; boundary=frame")
                self.end_headers()
                last = -1
                try:
                    while True:
                        if state["n"] == last or state["frame"] is None:
                            time.sleep(0.03)
                            continue
                        last = state["n"]
                        ok, jpg = cv2.imencode(".jpg", state["frame"],
                                                [cv2.IMWRITE_JPEG_QUALITY, args.quality])
                        if ok:
                            self.wfile.write(BOUNDARY)
                            self.wfile.write(jpg.tobytes())
                            self.wfile.write(b"\r\n")
                except (BrokenPipeError, ConnectionResetError):
                    return
            self.send_response(404)
            self.end_headers()

    srv = ThreadingHTTPServer(("0.0.0.0", args.port), Handler)
    print(f"[cam_stream] 就绪，PC 浏览器打开 http://192.168.1.99:{args.port} 即可看实时画面",
          flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
