#!/bin/bash
# 实时推理测试（充电/静态时做，不动电机）
sudo -n pkill -f rosmaster_main.py 2>/dev/null
cd ~/ZZZ || exit 1
timeout 240 python3 tools/car_live_infer.py --frames 30 --imgsz 320 2>&1 | tail -10
ls -l ~/ZZZ/data/live_infer.jpg 2>/dev/null
