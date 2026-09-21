#!/bin/bash
# 盘点车上现成的模型/框架/视觉程序（基础项 6 前置）
echo "== 框架 =="
python3 -c "import torch; print('torch', torch.__version__)" 2>/dev/null || echo "无 torch"
python3 -c "import ultralytics; print('ultralytics', ultralytics.__version__)" 2>/dev/null || echo "无 ultralytics"
python3 -c "import onnxruntime; print('onnxruntime', onnxruntime.__version__)" 2>/dev/null || echo "无 onnxruntime"
python3 -c "import tensorflow as tf; print('tf', tf.__version__)" 2>/dev/null || echo "无 tensorflow"

echo "== ~/yolov5-master =="
ls ~/yolov5-master 2>/dev/null | head -15
find ~/yolov5-master -maxdepth 2 -name "*.pt" 2>/dev/null | head -5

echo "== ~/yolov5-test-* =="
for d in ~/yolov5-test-*/; do echo "-- $d"; ls "$d" 2>/dev/null | head -5; done

echo "== ~/TensorFlow_demo =="
ls ~/TensorFlow_demo 2>/dev/null | head -10

echo "== ~/Rosmaster =="
ls ~/Rosmaster 2>/dev/null | head -10

echo "== ~/yahboomcar_ws =="
ls ~/yahboomcar_ws 2>/dev/null | head -10

echo "== vendor-follow 样例（一个） =="
ls ~/vendor-follow-HxfmUY 2>/dev/null | head -5

echo "== model-live 样例（一个） =="
ls ~/model-live-1ydr6if2 2>/dev/null | head -5
