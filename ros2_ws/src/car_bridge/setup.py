from setuptools import setup

package_name = "car_bridge"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="student",
    maintainer_email="student@example.com",
    description="自写 ROS2 串口/摄像头桥节点（ROSMASTER R2）",
    license="MIT",
    entry_points={
        "console_scripts": [
            "serial_bridge = car_bridge.serial_bridge:main",
            "camera_pub = car_bridge.camera_pub:main",
        ],
    },
)
