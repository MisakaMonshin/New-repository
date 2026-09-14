# car.vision —— 视觉巡线模块

独立实现的 HSV 巡线：ROI 内按颜色取掩膜 → 求线心横坐标 → 归一化偏差 → PID 转向。

## 离线调参（无需硬件）

```bash
# 用图片/视频跑一遍，打印偏差与转向量
python - <<'PY'
import cv2
from car.vision import line_follow as lf
img = cv2.imread("data/raw/sample.jpg")
err, info = lf.line_error(img)          # 黑线预设；红线用 lf.HSV_RED_LINE
print("error =", err, "area =", info["area"])
cv2.imwrite("data/raw/mask.png", info["mask"])
PY
```

## 上车

```python
from car.vision import line_follow as lf
from car.rosmaster import Rosmaster
pid = lf.PID(kp=0.8, ki=0.0, kd=0.1, out_limit=1.0)
with Rosmaster("/dev/myserial") as car:
    car.set_auto_report(True); car.start_receive()
    while True:
        ok, frame = cap.read()
        err, _ = lf.line_error(frame)          # 改阈值/ROI 以适配现场
        if err is None:
            car.set_car_run(0, 0); continue    # 丢线停车
        vx, vz = lf.steering_vz(err, pid, base_vx=0.3)
        car.set_car_motion(vx, 0.0, vz)
```

## 参数

- 颜色阈值：`HSV_BLACK_LINE` / `HSV_RED_LINE`（现场用滑动条工具再标定）。
- ROI：默认下半幅 `(0.4, 1.0)`，可按摄像头安装高度调整。
- PID：先调 `kp`，加 `kd` 抑制抖动，`ki` 一般留 0。
