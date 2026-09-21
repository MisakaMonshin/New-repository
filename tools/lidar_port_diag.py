#!/usr/bin/env python3
"""诊断雷达接口（详细版：尝试识别 CP2102 + 列窗口口）。"""
from __future__ import annotations

import glob
import serial.tools.list_ports

for p in serial.tools.list_ports.comports():
    print("port:", p.device, "| desc:", p.description, "| hwid:", p.hwid)
print("glob /dev/rplidar*:", glob.glob("/dev/rplidar*"))
print("glob /dev/ttyUSB*:", glob.glob("/dev/ttyUSB*"))

import serial, time
for dev in sorted(set(glob.glob('/dev/ttyUSB*'))):
    for baud in (115200, 230400, 38400):
        try:
            s = serial.Serial(dev, baud, timeout=1.5)
            s.setDTR(False)
            s.write(b"\xA5\x20")
            time.sleep(0.2)
            data = s.read(2048)
            s.write(b"\xA5\x25")
            time.sleep(0.1)
            s.close()
            print(dev, baud, "->", len(data), "bytes", data[:16].hex(" "))
        except Exception as e:
            print(dev, baud, "ERR", e)
