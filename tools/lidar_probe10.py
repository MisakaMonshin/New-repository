#!/usr/bin/env python3
"""雷达直测：沿用此前成功顺序 setDTR(False) → 等 0.5s → SCAN → 等 1.2s。"""
import serial, time

s = serial.Serial("/dev/rplidar", 115200, timeout=1.0)
s.setDTR(False)
time.sleep(0.5)
s.write(b"\xA5\x20")
time.sleep(0.2)
data = s.read(4096)
print("SCAN 读到:", len(data), "字节", data[:20].hex(" ") if data else "")
s.write(b"\xA5\x25")
time.sleep(0.2)
s.close()
