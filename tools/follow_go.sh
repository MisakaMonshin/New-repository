#!/bin/bash
# 物体跟随实控（限时自停）。先清场：杀自启动/OLED程序与其余占用串口的进程
sudo -n pkill -f rosmaster_main.py 2>/dev/null
sudo -n pkill -f remote_server.py 2>/dev/null
sudo -n pkill -f follow_person.py 2>/dev/null
sleep 1
cd ~/ZZZ || exit 1
setsid nohup python3 car/follow_person.py --seconds 75 --speed 30 --near-height 0.55 \
    >/tmp/follow.log 2>&1 </dev/null &
sleep 4
echo "PID: $(pgrep -f follow_person.py)"
head -8 /tmp/follow.log
