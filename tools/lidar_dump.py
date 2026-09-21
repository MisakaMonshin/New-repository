#!/usr/bin/env python3
"""抓 slammtec scan 原始帧存盘供离线协议分析（工具用途，不是最终驱动）。"""
import serial, time
s = serial.Serial("/dev/rplidar", 115200, timeout=1.0)
s.setDTR(False)
s.write(b"\xA5\x20")
time.sleep(1.5)
chunk = s.read(4096)
s.write(b"\xA5\x25"); time.sleep(0.2); s.close()
out = "/home/pi/ZZZ/data/lidar_raw.bin"
with open(out, "wb") as f:
    f.write(chunk)
print(f"wrote {len(chunk)} bytes -> {out}")
