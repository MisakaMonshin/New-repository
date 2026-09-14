#!/usr/bin/env python3
"""自写 ROS2 摄像头节点：采集并发布 sensor_msgs/Image（加分项）。

运行：``ros2 run car_bridge camera_pub --ros-args -p device:=0``
依赖：opencv-python、cv_bridge（板端 apt: ros-<distro>-cv-bridge）。
"""
from __future__ import annotations

import cv2
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image


class CameraPublisher(Node):
    def __init__(self) -> None:
        super().__init__("camera_pub")
        self.declare_parameter("device", 0)
        self.declare_parameter("topic", "camera/image_raw")
        self.declare_parameter("fps", 15.0)
        dev = int(self.get_parameter("device").value)
        self.cap = cv2.VideoCapture(dev)
        self.bridge = CvBridge()
        self.pub = self.create_publisher(Image, self.get_parameter("topic").value, 10)
        self.create_timer(1.0 / float(self.get_parameter("fps").value), self.tick)
        self.get_logger().info(f"camera_pub 启动, device={dev}")

    def tick(self) -> None:
        ok, frame = self.cap.read()
        if not ok:
            return
        msg = self.bridge.cv2_to_imgmsg(frame, encoding="bgr8")
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "camera_link"
        self.pub.publish(msg)


def main() -> None:
    rclpy.init()
    node = CameraPublisher()
    try:
        rclpy.spin(node)
    finally:
        node.cap.release()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
