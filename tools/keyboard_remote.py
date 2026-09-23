#!/usr/bin/env python3
"""PC 键盘遥控（Windows 控制台）。配套车端 car/remote_server.py（UDP 9999）。

用法::

    ./.venv/Scripts/python.exe tools/keyboard_remote.py --host 192.168.1.99

按键：W 前进  S 后退  A/D 左右转向  X/空格 停车+回正  F 看遥测  Q 安全退出
"""
from __future__ import annotations

import argparse
import socket
import sys
import time

import msvcrt

HELP = "W前进 S后退 A/D原地转向 J/K横移 X停 F遥测 Q退出"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="192.168.1.99")
    ap.add_argument("--port", type=int, default=9999)
    args = ap.parse_args()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(0.2)

    def send(cmd: str, note: str = "") -> None:
        sock.sendto(cmd.encode(), (args.host, args.port))
        print(f"\r→ {cmd} {note}".ljust(50), end="", flush=True)

    print("UDP 遥控已启动 →", f"{args.host}:{args.port}")
    print(HELP)
    while True:
        if msvcrt.kbhit():
            ch = msvcrt.getwche().lower()
            if ch == "w":
                send("F", "前进")
            elif ch == "s":
                send("B", "后退")
            elif ch == "x" or ch == " ":
                send("S", "停车")
            elif ch == "a":
                send("L", "左转")
            elif ch == "d":
                send("R", "右转")
            elif ch == "j":
                send("J", "横移左")
            elif ch == "k":
                send("K", "横移右")
            elif ch == "c":
                send("C", "回正")
            elif ch == "f":
                send("D", "遥测")
            elif ch == "q":
                send("Q", "退出(车已安全停车)")
                sock.close()
                return 0
            elif ch == "\x03":  # Ctrl-C
                send("S", "Ctrl-C 停车")
                sock.close()
                return 0
        time.sleep(0.05)


if __name__ == "__main__":
    raise SystemExit(main())
