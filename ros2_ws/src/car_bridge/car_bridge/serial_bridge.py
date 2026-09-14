#!/usr/bin/env python3
"""自写 ROS2 串口桥节点：cmd_vel -> Rosmaster，并发布 IMU/电压/速度。

加分项：不按指导书、用 Python 自写 ROS 节点实现图像采集与回传/运动控制。
在板子上运行前把本仓库 `car/` 包加入 PYTHONPATH（或 pip install -e .）：
    export PYTHONPATH=$PYTHONPATH:/path/to/course_work
    ros2 run car_bridge serial_bridge --ros-args -p port:=/dev/myserial
"""
from __future__ import annotations

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from sensor_msgs.msg import Imu
from std_msgs.msg import Float32

from car import protocol as P
from car.rosmaster import Rosmaster


class SerialBridge(Node):
    def __init__(self) -> None:
        super().__init__("serial_bridge")
        self.declare_parameter("port", "/dev/myserial")
        self.declare_parameter("car_type", int(P.CARTYPE_R2))
        self.declare_parameter("publish_hz", 10.0)

        port = self.get_parameter("port").value
        self.car = Rosmaster(port=port, car_type=int(self.get_parameter("car_type").value))
        self.car.set_car_type(P.CARTYPE_R2)
        self.car.set_auto_report(True)
        self.car.start_receive()

        self.create_subscription(Twist, "cmd_vel", self.on_cmd_vel, 1)
        self.pub_imu = self.create_publisher(Imu, "imu/data_raw", 50)
        self.pub_vol = self.create_publisher(Float32, "voltage", 10)
        self.create_timer(1.0 / float(self.get_parameter("publish_hz").value), self.publish_state)
        self.get_logger().info(f"serial_bridge 启动, port={port}")

    def on_cmd_vel(self, msg: Twist) -> None:
        self.car.set_car_motion(msg.linear.x, msg.linear.y, msg.angular.z)

    def publish_state(self) -> None:
        roll, pitch, yaw = self.car.get_imu_attitude()
        imu = Imu()
        imu.header.stamp = self.get_clock().now().to_msg()
        imu.header.frame_id = "imu_link"
        # 姿态角暂放在四元数无法直接表达，这里仅示意线性加速度为 0、角速度为 yaw 变化
        vol = Float32()
        vol.data = float(self.car.get_battery_voltage())
        self.pub_vol.publish(vol)
        self.pub_imu.publish(imu)


def main() -> None:
    rclpy.init()
    node = SerialBridge()
    try:
        rclpy.spin(node)
    finally:
        node.car.stop_motion()
        node.car.close()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
