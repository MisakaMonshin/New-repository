#!/bin/bash
# 1) 能否 pip 装纯 python 驱动  2) 直接 raw 发 SCAN 命令看返回帧
pip3 install --quiet --disable-pip-version-check rplidar-roboticia 2>&1 | tail -2 && echo PIP_OK || echo PIP_FAIL

timeout 6 python3 - <<'EOF'
import serial, time
s = serial.Serial("/dev/rplidar", 115200, timeout=0.5)
s.write(b"\xA5\x20")            # SLAMTEC SCAN 命令
time.sleep(0.3)
chunk = s.read(600)
print("收到", len(chunk), "字节")
print("sample:", chunk[:60].hex(" "))
patterns = {
    b"\xA5\x5A": "响应描述符(SLAMTEC)",
    b"\xFA": "A系列扫描帧头(0xFA)",
    b"\xFE": "弱信号帧头(0xFE)",
}
for k, v in patterns.items():
    if k in chunk: print("命中:", v)
s.write(b"\xA5\x25"); time.sleep(0.1)   # STOP
s.close()
EOF
