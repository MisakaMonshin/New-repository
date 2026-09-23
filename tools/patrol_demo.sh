#!/bin/bash
# 自动寻路演示一键启动（跑 + 录像同时，录像即报告证据）：
#   bash tools/patrol_demo.sh [秒数=45] [angle-offset=0] [附加 patrol 参数...]
# 例：bash tools/patrol_demo.sh 45 0 --flip
# 场地要求：横向净空 ≥1m；纸箱备好（挡前→绕行→移箱→恢复）。
SEC=${1:-45}
OFF=${2:-0}
shift 2 2>/dev/null || shift $#
cd ~/ZZZ || exit 1
sudo -n pkill -f '[r]osmaster_main.py' 2>/dev/null
pkill -f '[p]atrol.py' 2>/dev/null
pkill -f '[c]am_stream.py' 2>/dev/null
sleep 1
OUT="data/patrol_demo_$(date +%m%d_%H%M%S).mp4"
setsid nohup bash tools/record_cam.sh "$((SEC + 5))" "$OUT" >/tmp/record.log 2>&1 </dev/null &
sleep 1
echo "录像中 -> $OUT"
timeout $((SEC + 25)) python3 car/patrol.py --seconds "$SEC" --speed 20 \
    --angle-offset "$OFF" "$@"
sleep 6
echo "== 演示完成 =="
ls -lh "$OUT" 2>/dev/null && echo "录像可用（scp 或 MobaXterm 拉回本机存档）"
