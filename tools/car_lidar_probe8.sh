#!/bin/bash
# 版式最终校准：byte1 低7位=角度高位, byte2=低8位，C=byte1 bit0
timeout 15 python3 - <<'EOF'
import serial, time
s = serial.Serial("/dev/rplidar", 115200, timeout=1.0)
s.setDTR(False)
s.write(b"\xA5\x20")
time.sleep(1.2)
chunk = s.read(8192)[7:]
s.write(b"\xA5\x25"); time.sleep(0.2); s.close()
prev = None
bad = 0
for k in range(80):
    b = chunk[5*k:5*k+5]
    if len(b) < 5: break
    quality = b[0] >> 2
    start = b[0] & 1
    inv = (b[0] >> 1) & 1
    chk = b[1] & 1
    angle = (((b[1] & 0x7F) << 8) | b[2]) * 0.25
    dist = b[3] | (b[4] << 8)
    mono = "OK"
    if prev is not None and quality and dist:
        d = angle - prev
        if 0 < prev < 355 and (d < -1 or d > 5): 
            mono = f"JUMP {d:+.1f}"
    if quality:
        prev = angle
    print(f"#{k:02d} q={quality:2d} S={start} angle={angle:6.2f} dist={dist:4d} C={(b[1]&1)} {mono}")
EOF
