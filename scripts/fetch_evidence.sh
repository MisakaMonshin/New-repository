#!/bin/bash
# 一键取回车上证据（照片必拉；视频列清单后可选择全拉）：
#   bash scripts/fetch_evidence.sh            # 默认目标 ssh 别名 car
#   bash scripts/fetch_evidence.sh pi@192.168.1.99
TARGET=${1:-car}
DEST="$HOME/Desktop/car_evidence"
mkdir -p "$DEST/photos" "$DEST/videos"

echo "== 1) 拉取照片/小文件 =="
for p in "~/ZZZ/data/*.jpg" "~/ZZZ/data/*.png" "~/captures/*.jpg"; do
    scp "$TARGET:$p" "$DEST/photos/" 2>/dev/null && echo "  已拉 $p"
done
echo "  照片目录: $DEST/photos  ($(ls "$DEST/photos" 2>/dev/null | wc -l) 个文件)"

echo "== 2) 车上视频清单 =="
ssh "$TARGET" 'ls -lh ~/ZZZ/data/*.mp4 2>/dev/null' || echo "  (无视频)"

echo "== 3) 拉取全部视频（每个约 6~9MB，WiFi 下几十秒）输入 y 继续 =="
read -r a
if [ "$a" = "y" ]; then
    scp "$TARGET:~/ZZZ/data/*.mp4" "$DEST/videos/" && echo "  完成 → $DEST/videos"
else
    echo "  已跳过（可重跑本脚本）"
fi
