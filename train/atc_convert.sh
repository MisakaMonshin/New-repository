#!/usr/bin/env bash
# ATC 模型转换模板：ONNX/ckpt -> Ascend .om
# 在装有 CANN 的 Linux / Orange Pi AIpro 上执行。
# 使用前先 `npu-smi info` 确认芯片型号，替换 --soc_version。
set -euo pipefail

MODEL="${1:-yolov5s.onnx}"          # 输入模型
OUTPUT="${2:-yolov5s_r2}"           # 输出前缀（生成 <OUTPUT>.om）
SOC="${SOC_VERSION:-Ascend310B4}"   # 按 npu-smi 实际填写，如 Ascend310B4 / Ascend310P3

atc --model="${MODEL}" \
    --framework=5 \
    --output="${OUTPUT}" \
    --input_format=NCHW \
    --input_shape="images:1,3,640,640" \
    --soc_version="${SOC}"

echo "生成: ${OUTPUT}.om  (soc=${SOC})"
