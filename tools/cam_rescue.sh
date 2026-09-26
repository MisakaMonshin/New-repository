#!/bin/bash
# 相机一键救场（演示现场用）：bash tools/cam_rescue.sh
# 流程：释放占用 → 抓帧检测 → 失败则软拔插 → 再验证；成功即返回 OK。
cd ~/ZZZ || exit 1

echo "== 1) 释放相机占用 =="
pkill -f '[w]eb_view.py' 2>/dev/null
pkill -f '[f]ollow_light.py' 2>/dev/null
pkill -f '[f]ollow_person.py' 2>/dev/null
pkill -f '[c]am_stream.py' 2>/dev/null
sudo -n pkill -f '[r]osmaster_main.py' 2>/dev/null
sleep 2

try_grab() {
    rm -f /tmp/cam_rescue.jpg
    ffmpeg -y -loglevel error -f v4l2 -input_format mjpeg -i /dev/video0 \
        -frames:v 1 -update 1 /tmp/cam_rescue.jpg 2>/dev/null
    [ -s /tmp/cam_rescue.jpg ]
}

try_grab && { echo "== 相机 OK（无需修复）✓ =="; echo "样例帧: /tmp/cam_rescue.jpg"; exit 0; }

echo "== 2) 软拔插修复 =="
[ -e /dev/video0 ] && echo "节点存在但打不开" || echo "节点不存在"
DEV=$(for d in /sys/bus/usb/devices/*/; do
    [ "$(cat "$d/idVendor" 2>/dev/null)" = "2bc5" ] && \
    [ "$(cat "$d/idProduct" 2>/dev/null)" = "050f" ] && basename "$d"
done | head -1)
echo "相机 USB: $DEV"
sudo -n sh -c "echo $DEV > /sys/bus/usb/drivers/usb/unbind"; sleep 2
sudo -n sh -c "echo $DEV > /sys/bus/usb/drivers/usb/bind"; sleep 4

try_grab && { echo "== 软拔插成功，相机可用 ✓ =="; echo "样例帧: /tmp/cam_rescue.jpg"; exit 0; }

sleep 2
try_grab && { echo "== 二次尝试成功，相机可用 ✓ =="; exit 0; }

echo "!! 仍失败：请物理拔插相机 USB 线或换一个 USB 口"
exit 1
