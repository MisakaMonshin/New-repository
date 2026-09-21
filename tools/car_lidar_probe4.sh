#!/bin/bash
# A1 电机驱动方式探测：DTR/SET_MOTOR_PWM 组合，抓够一帧扫描数据
timeout 20 python3 - <<'EOF'
import serial, time
s = serial.Serial("/dev/rplidar", 115200, timeout=0.5)

def try_mode(name, setup, wait=1.2):
    try:
        s.reset_input_buffer()
        setup()
        time.sleep(wait)
        chunk = s.read(4096)
        counts = {hex(b): chunk.count(b) for b in (0xFA, 0xFE)}
        print(f"{name}: {len(chunk)} bytes  头统计 {counts}  样例 {chunk[:16].hex(' ')}")
        s.write(b"\xA5\x25"); time.sleep(0.2)          # STOP
        return len(chunk)
    except Exception as e:
        print(name, "ERR", e)
        return 0

try_mode("DTR=True  ", lambda: s.setDTR(True))
try_mode("DTR=False ", lambda: s.setDTR(False))
try_mode("A5,24,00FF", lambda: s.write(b"\xA5\x24\xFF\x00"))
s.close()
print("done")
EOF
