#!/bin/bash
# 雷达型号与占用诊断（SLAM A1? YDLIDAR? 哪个 ttyUSB?）
echo "== 串口与 udev 规则 =="
ls -l /dev/rplidar* /dev/ydlidar* /dev/ttyUSB* 2>/dev/null
[ -f ~/rplidar.rules ] && cat ~/rplidar.rules

echo "== 厂家雷达相关代码 =="
find ~/Rosmaster ~/yahboomcar_ws ~/yolov5-master -maxdepth 3 -iname "*lidar*" -o -iname "*slam*" 2>/dev/null | head -8

echo "== 正在占用 CP2102 的进程 =="
for fd in /proc/[0-9]*/fd/*; do
  link=$(readlink "$fd" 2>/dev/null)
  case "$link" in
    /dev/ttyUSB0|/dev/ttyUSB1)
      pid=${fd#\/proc\/}; pid=${pid%%/*}
      echo "占用 $link -> pid $(tr '\0' ' ' < /proc/$pid/cmdline | head -c 90)"
      ;;
  esac
done | sort -u | head -8

echo "== raw 字节试探（不安装任何东西） =="
timeout 3 python3 - <<'EOF' 2>/dev/null
import glob, os, time
import serial
for dev, bauds in [("/dev/ttyUSB0", (115200, 230400)), ("/dev/ttyUSB1", (115200,))]:
    for baud in bauds:
        try:
            s = serial.Serial(dev, baud, timeout=0.2)
            chunk = s.read(48)
            s.close()
            print(dev, baud, "->", chunk[:24].hex(" ") if chunk else "(无数据)")
        except Exception as e:
            print(dev, baud, "ERR", e)
EOF
