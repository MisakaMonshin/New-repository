#!/bin/bash
# 基础项 6 试验：现成 yolov5s 模型对刚才抓到的实拍图推理一次
cd ~/yolov5-master || exit 1
IMG=~/ZZZ/data/cam_check_video0.jpg
ls -l "$IMG" || exit 1

# 先关掉随启动大程序占相机的问题（推理不需要相机，但避免干扰）
sudo -n pkill -f rosmaster_main.py 2>/dev/null

timeout 240 python3 detect.py --weights yolov5s.pt --source "$IMG" \
    --imgsz 640 --project ~/ZZZ/data --name infer --exist-ok 2>&1 | tail -8

echo "== 产物 =="
ls -l ~/ZZZ/data/infer/ 2>/dev/null
