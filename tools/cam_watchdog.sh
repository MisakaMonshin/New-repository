#!/bin/bash
# 相机守护（演示期间后台跑）：只监控 /dev/video0 节点存在性——
# 节点丢失（今天的高频故障模式）即自动软拔插；不占用相机（不干扰面板推流）。
# 用法：setsid nohup bash tools/cam_watchdog.sh >/tmp/cam_watchdog.log 2>&1 &
cd ~/ZZZ || exit 1
echo "[watchdog] 启动 $(date +%H:%M:%S)"
while true; do
    if [ ! -e /dev/video0 ]; then
        echo "[watchdog] $(date +%H:%M:%S) 节点丢失 → 软拔插"
        DEV=$(for d in /sys/bus/usb/devices/*/; do
            [ "$(cat "$d/idVendor" 2>/dev/null)" = "2bc5" ] && \
            [ "$(cat "$d/idProduct" 2>/dev/null)" = "050f" ] && basename "$d"
        done | head -1)
        if [ -n "$DEV" ]; then
            sudo -n sh -c "echo $DEV > /sys/bus/usb/drivers/usb/unbind"
            sleep 2
            sudo -n sh -c "echo $DEV > /sys/bus/usb/drivers/usb/bind"
            sleep 3
            [ -e /dev/video0 ] && echo "[watchdog] 恢复成功 ✓" || echo "[watchdog] 恢复失败（需物理检查 USB）"
        else
            echo "[watchdog] 找不到相机 USB 设备（被拔了？）"
        fi
    fi
    sleep 3
done
