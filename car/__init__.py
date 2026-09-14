"""car —— ROSMASTER R2（昇腾 Orange Pi AIpro）控制包。

模块：
* :mod:`car.protocol`  —— 扩展板串口协议编解码（纯函数，可离线单测）
* :mod:`car.rosmaster` —— 基于 pyserial 的高层控制类
"""
from . import protocol
from .rosmaster import Rosmaster

__all__ = ["protocol", "Rosmaster"]
