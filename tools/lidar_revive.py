#!/usr/bin/env python3
"""雷达救砖：发 RESET → 等 1 秒 → 重启 scan → 读取。"""
import serial, time

for retry in range(3):
    try:
        s = serial.Serial("/dev/rplidar", 115200, timeout=0.8)
        s.setDTR(True)
        time.sleep(0.1)
        s.setDTR(False)
        time.sleep(0.4)
        s.write(b"\xA5\x88")          # RESET
        time.sleep(0.6)
        s.write(b"\xA5\x20")          # SCAN
        time.sleep(0.6)
        data = s.read(4096)
        s.write(b"\xA5\x25")
        s.close()
        print(f"尝试 {retry+1}$: {len(data)} bytes", (data[:20].hex(" ") if data else ""))
        if len(data) > 100:
            print("雷达恢复正常！")
            break
    except Exception as e:
        print("ERR", e)
