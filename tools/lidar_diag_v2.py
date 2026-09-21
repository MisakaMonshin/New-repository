#!/usr/bin/env python3
"""ju在 Motor 诊断版：确认雷达旋转与 scan 数据。"""
from __future__ import annotations

import serial
import sys
import time

port = "/dev/rplidar"
try:
    s = serial.Serial(port, 115200, timeout=1.0, exclusive=False)
except Exception as e:
    print("open ERR:", e)
    raise SystemExit(1)

print("open OK:", s.name)
try:
    s.setDTR(False)
    time.sleep(0.5)
    s.write(b"\xA5\x20")
    time.sleep(0.1)
    total = 0
    for i in range(8):
        chunk = s.read(1024)
        total += len(chunk)
        head = chunk[:16].hex(" ")
        print(f"轮 {i}: +{len(chunk)}B  {head}")
    print("总字节:", total)
finally:
    s.write(b"\xA5\x25")
    time.sleep(0.2)
    s.close()
print("done")
