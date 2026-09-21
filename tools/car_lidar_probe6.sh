#!/bin/bash
# A1 五字节样本格式暴力对齐 + 解码验证（角度应连续、距离应合理）
timeout 15 python3 - <<'EOF'
import serial, time
s = serial.Serial("/dev/rplidar", 115200, timeout=1.0)
try:
    s.setDTR(False)
    s.write(b"\xA5\x20")
    time.sleep(1.5)
    chunk = s.read(8192)[7:]
    print("数据字节:", len(chunk), "=", len(chunk)/5, "个样本(假设)")
    for off in range(5):
        g = chunk[off:off + 5*(len(chunk)//5)]
        ok1 = sum(1 for i in range(0, len(g)-5, 5)
                  if ((g[i] >> 1) & 1) != (g[i] & 1))
        ok2 = sum(1 for i in range(0, len(g)-5, 5) if g[i+1] & 0x80)
        print(f"offset {off}: S互斥 {ok2}/{len(g)//5}, C位=1 {ok1}/{len(g)//5}")
    # 用 offset=2 试解码前几组
    off = 2
    for k in range(5):
        b = chunk[off:off+5]
        quality = b[0] >> 2
        start = (b[0] >> 1) & 1
        inv = b[0] & 1
        chk = (b[1] >> 7) & 1
        angle_raw = ((b[1] & 0x7F) << 7) | (b[2] & 0x7F)
        dist = b[3] | (b[4] << 8)
        print(f"S={start} q={quality:2d} C={chk} angle={angle_raw*0.25:6.2f}° dist={dist}mm")
        off += 5
    s.write(b"\xA5\x25"); time.sleep(0.3)
    s.close()
except Exception as e:
    print("ERR", e)
EOF
