#!/bin/bash
# 一命令重开数据面板（清占用→启动→自检）：bash tools/panel_go.sh
cd ~/ZZZ || exit 1
pkill -f '[w]eb_view.py' 2>/dev/null
sudo -n pkill -f '[r]osmaster_main.py' 2>/dev/null
sleep 1
setsid nohup python3 tools/web_view.py >/tmp/web_view.log 2>&1 </dev/null &
sleep 4
echo "面板 PID: $(pgrep -f '[w]eb_view.py' | head -1)"
curl -s --max-time 4 http://127.0.0.1:8082/api/status | grep -o '"cam": "[^"]*"\|"battery": "[^"]*"' || echo "启动失败，看 /tmp/web_view.log"
echo "浏览器打开: http://192.168.1.99:8082 （手机同地址）"
