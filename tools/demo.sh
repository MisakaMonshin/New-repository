#!/bin/bash
# 验收演示数字菜单（防手抖版）：bash tools/demo.sh → 按数字回车即可
cd ~/ZZZ || exit 1
while true; do
cat <<'M'
================ 验收演示菜单 ================
 1 数据面板(浏览器 :8082)   2 四轮自检(垫起!)
 3 相机存图                 4 遥控服务(车端)
 5 灯光跟随(手机手电)        6 跟随人(深色衣)
 7 自动寻路(绕箱+录像)       8 单独录像50s
 9 雷达冒烟                 10 电量/参数查询
 11 灯光开(白)               12 灯光关(红蓝等见 tools/light.py)
 13 手柄认轴(不动车)          14 手柄实控(插上USB后)
 0 急停清理(杀全部运动程序)   q 退出菜单
==============================================
M
    read -rp "选择: " c
    case $c in
        1) python3 tools/web_view.py ;;
        2) python3 scripts/oncar_check.py --port /dev/myserial --speed 25 ;;
        3) ffmpeg -y -f v4l2 -input_format mjpeg -i /dev/video0 -frames:v 1 -update 1 data/cam_demo.jpg \
             && echo "已存 data/cam_demo.jpg" ;;
        4) python3 car/remote_server.py ;;
        5) python3 car/follow_light.py --seconds 60 --speed 20 ;;
        6) python3 car/follow_person.py --seconds 60 --speed 20 ;;
        7) bash tools/patrol_demo.sh 45 0 ;;
        8) bash tools/record_cam.sh 50 "data/demo_$(date +%H%M%S).mp4" ;;
        9) python3 tools/lidar_smoke.py ;;
        10) python3 tools/read_params.py ;;
        11) python3 tools/light.py on ;;
        12) python3 tools/light.py off ;;
        13) python3 car/gamepad_drive.py --dry ;;
        14) python3 car/gamepad_drive.py --seconds 300 ;;
        0) sudo -n pkill -f '[p]atrol.py'; pkill -f '[f]ollow_light.py'; \
             pkill -f '[f]ollow_person.py'; pkill -f '[r]emote_server.py'; \
             pkill -f '[w]eb_view.py'; echo "已清理（运动程序均带安全停车）" ;;
        q) exit 0 ;;
        *) echo "?? 0-10 / q" ;;
    esac
done
