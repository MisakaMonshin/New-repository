#!/bin/bash
# angle = ((b2_低7位) << 7 | b1_低7位) * 0.25°（高低字序互换版）+ 8 组连续角位移统计
timeout 15 python3 - <<'EOF'
import serial, time, statistics
s = serial.Serial("/dev/rplidar", 115200, timeout=1.0)
s.setDTR(False)
s.write(b"\xA5\x20")
time.sleep(1.2)
chunk = s.read(8192)[7:]
s.write(b"\xA5\x25"); time.sleep(0.2); s.close()
prev = None
deltas = []
rows = 0
for k in range(120):
    b = chunk[5*k:5*k+5]
    if len(b) < 5: break
    quality = b[0] >> 2
    if quality == 0 or (b[3] | (b[4] << 8)) == 0:
        continue
    angle = (((b[2] & 0x7F) << 7) | (b[1] >> 1)) * 0.25
    dist = b[3] | (b[4] << 8)
    if prev is not None:
        d = angle - prev
        if d < -350: d += 360
        if d < 0 or d > 6:
            rows += 1
        deltas.append(d)
    prev = angle
    if k % 8 == 0:
        print(f"angle={angle:6.2f} dist={dist}")
print(f"\n相邻两帧平均位移: {statistics.mean(deltas):+.3f}° | 异常跳跃 {rows} 次（应为 0）")
EOF
