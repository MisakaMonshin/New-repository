#!/bin/bash
# DTR + SCAN 组合（上次分别测了 DTR 和 SCAN，这次要同开）
timeout 20 python3 - <<'EOF'
import serial, time
s = serial.Serial("/dev/rplidar", 115200, timeout=0.5)

def mode(name, setup, wait=1.5):
    s.reset_input_buffer()
    setup()
    time.sleep(wait)
    chunk = s.read(8192)
    counts = {hex(b): chunk.count(b) for b in (0xFA, 0xFE)}
    print(f"{name}: {len(chunk)} bytes  {counts}  样例 {chunk[:20].hex(' ')}")
    s.write(b"\xA5\x25"); time.sleep(0.3)

mode("DTR=True + SCAN   ", lambda: (s.setDTR(True),  s.write(b"\xA5\x20")))
mode("DTR=False+ SCAN   ", lambda: (s.setDTR(False), s.write(b"\xA5\x20")))
s.close()
print("done")
EOF
