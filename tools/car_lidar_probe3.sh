#!/bin/bash
# 直接发 SLAMTEC SCAN 命令抓原始帧（用于 autofeat 协议解析校准）
timeout 12 python3 - <<'EOF'
import serial, time
try:
    s = serial.Serial("/dev/rplidar", 115200, timeout=1.0)
    s.write(b"\xA5\x20")
    time.sleep(0.4)
    chunk = s.read(2048)
    print("bytes =", len(chunk))
    print("head48:", chunk[:48].hex(" "))
    counts = {b: chunk.count(b) for b in (0xFA, 0xFE, 0xFC, 0xFD)}
    print("帧头统计:", {hex(k): v for k, v in counts.items()})
    s.write(b"\xA5\x25"); time.sleep(0.2)
    s.close()
    print("STOP sent")
except Exception as e:
    print("ERR", e)
EOF
