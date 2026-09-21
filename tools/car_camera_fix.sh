#!/bin/bash
# 车上排障：查自启动服务 → 停掉占相机的 rosmaster_main → 重试抓图
echo "== rosmaster/yahboom 服务 =="
systemctl list-units --type=service --no-pager 2>/dev/null | grep -iE "rosmaster|yahboom" | head -5

echo "== 查开机自启位置 =="
grep -rn "rosmaster_main" /etc/systemd/system /etc/rc.local /home/pi/.config/autostart /etc/xdg/autostart 2>/dev/null | head -5

echo "== 停止占相机的自启动程序 =="
sudo -n pkill -f rosmaster_main.py && echo STOPPED || echo "ALREADY_STOPPED/FAIL"
sleep 1

echo "== 重试抓图 =="
cd ~/ZZZ && timeout 40 python3 tools/probe_cameras.py 2>/dev/null | tail -8
