# ros2_ws —— 自写 ROS2 工作区（加分项：自写图像采集回传 + ROS 节点）

> 目标：不按指导书，用 Python 自写 **串口桥** 与 **摄像头** 节点，体现"自写实现"，
> 对应加分项（10–20 分）。板端需已装 ROS2（Humble/Foxy，视镜像而定）。

## 节点

| 节点 | 作用 | 话题 |
|---|---|---|
| `serial_bridge` | 订阅 `cmd_vel` → 经串口驱动底盘；发布 `imu/data_raw`、`voltage` | `/cmd_vel`、`/imu/data_raw`、`/voltage` |
| `camera_pub` | 采集摄像头并发布图像 | `/camera/image_raw` |

## 在板子上构建运行

```bash
# 1) 把 car/ 包放到 PYTHONPATH（或在本仓库根 pip install -e .）
export PYTHONPATH=$PYTHONPATH:$(pwd)/..
# 2) 构建
cd ros2_ws
colcon build --packages-select car_bridge
source install/setup.bash
# 3) 运行
ros2 run car_bridge serial_bridge --ros-args -p port:=/dev/myserial
ros2 run car_bridge camera_pub --ros-args -p device:=0
# 4) 遥控
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.3}}"
```

## 依赖

- `opencv-python`、`cv_bridge`（`sudo apt install ros-<distro>-cv-bridge`）
- 本仓库 `car` 包（串口协议实现）

> 备注：骨架未在本机验证（本机无 ROS2）；板端联调时按实际发行版微调。
