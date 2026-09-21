#!/bin/bash
# 充电后：1) 真实电量读数 2) 跟随算法 dry 测试（不动车）
sudo -n pkill -f rosmaster_main.py 2>/dev/null
cd ~/ZZZ || exit 1

echo "== 电量（拔充电器后） =="
timeout 10 python3 - <<'EOF' 2>/dev/null
import sys, time
sys.path.insert(0, ".")
from car.rosmaster import Rosmaster
from car import protocol as P
car = Rosmaster(port="/dev/myserial", car_type=P.CARTYPE_R2)
car.start_receive(); car.set_auto_report(True); time.sleep(0.8)
raw = car.get_battery_voltage()
print(f"battery_raw={raw}  ≈{raw/10:.1f} V (3S: 满电12.6 标称11.1 放电截止~10.0)")
car.reset_car_state(); car.close()
EOF

echo
echo "== follow_person dry 测试（此段约 30 秒，请人站在相机前） =="
timeout 30 python3 car/follow_person.py --dry 2>&1 | tail -8
