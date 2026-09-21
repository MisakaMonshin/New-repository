#!/bin/bash
# 干净地（重）启动车端遥控服务，与 ssh 会话彻底解耦
sudo -n pkill -9 -f remote_server.py 2>/dev/null || true
sleep 1
cd ~/ZZZ || exit 1
setsid nohup python3 car/remote_server.py >/tmp/remote.log 2>&1 </dev/null &
sleep 2
echo "PID: $(pgrep -f remote_server.py)"
tail -1 /tmp/remote.log
