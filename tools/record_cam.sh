#!/bin/bash
# 车端录像（报告/验收证据）：bash tools/record_cam.sh [秒数] [输出文件]
# 例：bash tools/record_cam.sh 50 data/patrol_demo.mp4
# 依赖 ffmpeg；与 patrol/follow 并行不冲突（相机与雷达/串口是不同设备）。
DUR=${1:-45}
OUT=${2:-data/demo_$(date +%H%M%S).mp4}
mkdir -p "$(dirname "$OUT")"
ffmpeg -y -loglevel error -f v4l2 -input_format mjpeg -video_size 640x480 \
    -i /dev/video0 -t "$DUR" -pix_fmt yuv420p "$OUT" 2>/tmp/record_err.log \
  || ffmpeg -y -loglevel error -f v4l2 -i /dev/video0 -t "$DUR" "$OUT" 2>/tmp/record_err.log
echo "录制完成 -> $OUT ($(du -h "$OUT" 2>/dev/null | cut -f1))"
