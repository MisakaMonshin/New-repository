#!/bin/bash
# 同步本项目到小车 ~/ZZZ（tar-over-ssh）。
# 勿用 PowerShell Compress-Archive：反斜杠路径条目车端 python zipfile 解不开（已踩坑）。
# 用法：bash scripts/deploy_to_car.sh [ssh目标]（默认 car）
set -euo pipefail
TARGET=${1:-car}
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
ITEMS=(AGENTS.md car tools scripts tests docs)
if [ -f requirements.txt ]; then
    ITEMS+=(requirements.txt)
fi
echo "打包: ${ITEMS[*]}"
tar czf - --exclude='__pycache__' --exclude='*.pyc' "${ITEMS[@]}" \
  | ssh "$TARGET" "mkdir -p ~/ZZZ && tar xzf - -C ~/ZZZ && echo 'OK -> ~/ZZZ'"
