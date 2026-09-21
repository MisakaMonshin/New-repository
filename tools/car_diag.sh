#!/bin/bash
# 车端诊断：谁在跑 remote_server、加载的是哪份 rosmaster.py、能否实例化
echo "== 运行中的 remote_server =="
ps -ef | grep -v grep | grep remote_server.py

echo "== py 文件时间 =="
ls -l ~/ZZZ/car/rosmaster.py ~/ZZZ/car/remote_server.py

echo "== 模块导入自检 =="
python3 - <<'EOF'
import sys
sys.path.insert(0, "/home/pi/ZZZ")
from car.rosmaster import Rosmaster
print("has reset_car_state:", hasattr(Rosmaster, "reset_car_state"))
EOF
