#!/bin/bash
# 重启雷达驱动测试（确保 setDTR(False) 在 write 之前 FIRST）
echo "== 检查雷达物理上电及 DTR 组合 =="
sudo -n pkill -f rosmaster_main.py 2>/dev/null
sudo -n pkill -f follow_person.py 2>/dev/null
sudo -n pkill -f patrol.py 2>/dev/null
sudo -n pkill -f remote_server.py 2>/dev/null

timeout 12 python3 - <<'EOF'
import serial, time
s = serial.Serial("/dev/rplidar", 115200, timeout=1.0)
s.setDTR(False)                 # 这一步让 SLAMTEC A1电机开始旋转
time.sleep(0.5)
s.write(b"\xA5\x20")            # 启动扫描
time.sleep(1.2)
n = len(s.read(4096))
print("启动扫描后收到字节:", n)
s.write(b"\xA5\x25")
s.close()
EOF
