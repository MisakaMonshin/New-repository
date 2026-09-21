#!/bin/bash
# 正确边界(offset=0)解码验证：打印 60 个样本，看角度连续性
timeout 15 python3 - <<'EOF'
import serial, time
s = serial.Serial("/dev/rplidar", 115200, timeout=1.0)
s.setDTR(False)
s.write(b"\xA5\x20")
time.sleep(1.2)
chunk = s.read(8192)[7:]
s.write(b"\xA5\x25"); time.sleep(0.2); s.close()
prev = None
for k in range(60):
    b = chunk[5*k:5*k+5]
    if len(b) < 5: break
    quality = b[0] >> 2
    start = (b[0] >> 1) & 1
    inv = b[0] & 1
    chk = (b[1] >> 7) & 1
    angle = (((b[1] & 0x7F) << 7) | (b[2] & 0x7F)) * 0.25
    dist = b[3] | (b[4] << 8)
    valid = (inv != start) and chk == 1 and quality != 0 and dist != 0
    tag = f"S{'!' if start else ' '} " if start else "    "
    print(f"#{k:02d} {tag}q={quality:2d} C={chk} angle={angle:6.2f} dist={dist:4d} inv={inv} {'OK' if (inv!=start and chk) else '.'}")
EOF
