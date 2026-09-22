#!/bin/bash
# 避障巡逻演示启动器（外场演示用）
# 用法（车上）：bash ~/ZZZ/tools/patrol_go.sh           # 限时 45s 实跑
#              bash ~/ZZZ/tools/patrol_go.sh dry       # 只决策不动车
MODE=${1:-live}
SECONDS_LIMIT=${2:-45}
sudo -n pkill -f rosmaster_main.py 2>/dev/null
sudo -n pkill -f follow_person.py 2>/dev/null
sudo -n pkill -f remote_server.py 2>/dev/null
sudo -n pkill -f patrol.py 2>/dev/null
sleep 1
cd ~/ZZZ || exit 1
if [ "$MODE" = "dry" ]; then
    exec python3 car/patrol.py --dry --seconds "$SECONDS_LIMIT"
else
    setsid nohup python3 car/patrol.py --seconds "$SECONDS_LIMIT" --speed 20 \
        >/tmp/patrol.log 2>&1 </dev/null &
    sleep 3
    echo "PID: $(pgrep -f patrol.py)"
    tail -3 /tmp/patrol.log
    echo "（看实时决策：ssh car 'tail -f /tmp/patrol.log'；停车：pkill -f patrol.py）"
fi
