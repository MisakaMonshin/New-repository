"""Rosmaster 扩展板串口协议编解码（独立实现）。

适用：Yahboom ROSMASTER R2 / YB-MUE02-V2.0 扩展板 / STM32 底盘固件 V3.x。
依据公开的扩展板通讯协议整理，为**独立实现**（非拷贝官方库），便于离线单测与报告。

帧结构（小端）::

    +-------+-------+-------+--------+--------+----------+
    | 0xFF  | 0xFC  |  LEN  |  FUNC  | DATA.. | CHECKSUM |
    +-------+-------+-------+--------+--------+----------+

* 下行(上位机->扩展板) 第二字节为 ``0xFC``；上行上报 第二字节为 ``0xFB``。
* ``LEN``      = 帧总字节数 - 2 = ``3 + len(DATA)``
* ``CHECKSUM`` = ``(LEN + FUNC + sum(DATA)) & 0xFF``
* 多字节整型均为小端 (little-endian)。
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import List, Optional, Tuple

HEAD = 0xFF
DEVICE_ID = 0xFC   # 下行
REPORT_ID = 0xFB   # 上行上报

# ---------------------------------------------------------------- 功能字
FUNC_AUTO_REPORT = 0x01      # 自动上报开关 [enable, forever]
FUNC_BEEP = 0x02             # 蜂鸣器     [int16 ms]
FUNC_PWM_SERVO = 0x03        # 单路 PWM 舵机 [id(1-4), angle(0-180)]
FUNC_PWM_SERVO_ALL = 0x04    # 四路 PWM 舵机 [a1,a2,a3,a4]
FUNC_RGB = 0x05              # RGB 灯 [id, r, g, b]
FUNC_RGB_EFFECT = 0x06       # RGB 特效 [effect, speed, parm]

FUNC_REPORT_SPEED = 0x0A     # 上报: 速度(3x int16 /1000) + 电量(int8? uint8)
FUNC_REPORT_MPU_RAW = 0x0B   # 上报: MPU9250 原始 9x int16
FUNC_REPORT_IMU_ATT = 0x0C   # 上报: 姿态角 3x int16 /10000
FUNC_REPORT_ENCODER = 0x0D   # 上报: 四轮编码器 4x int32
FUNC_REPORT_ICM_RAW = 0x0E   # 上报: ICM20948 原始 9x int16
FUNC_RESET_STATE = 0x0F      # 复位状态(停车/关灯/关蜂鸣器)

FUNC_MOTOR = 0x10            # 电机 PWM [m1,m2,m3,m4] int8 (-100..100, 127=保持)
FUNC_CAR_RUN = 0x11          # 离散运动 [car_type, state(0-7), int16 speed]
FUNC_MOTION = 0x12           # 连续运动 [car_type, int16 vx*1000, vy*1000, vz*1000]
FUNC_SET_MOTOR_PID = 0x13    # 速度 PID [int16 kp*1000, ki*1000, kd*1000, state]
FUNC_SET_YAW_PID = 0x14      # 偏航 PID (同结构)
FUNC_SET_CAR_TYPE = 0x15     # 车型 [car_type, 0x5F]

FUNC_UART_SERVO = 0x20       # 总线舵机 [id, int16 pulse, int16 run_time]
FUNC_UART_SERVO_ID = 0x21
FUNC_UART_SERVO_TORQUE = 0x22
FUNC_ARM_CTRL = 0x23
FUNC_ARM_OFFSET = 0x24

FUNC_AKM_DEF_ANGLE = 0x30    # 阿克曼默认(中位)角 [id, angle(60-120), state]
FUNC_AKM_STEER_ANGLE = 0x31  # 阿克曼转向角 [id(|0x80=同时调电机), angle(-45..45)]

# 阿克曼语义（官方 APP 协议"阿克曼配置"节）：中位角=前轮竖直向前时的舵机角，
# 60..120，临时修改断电失效（forever=0x5F 才写 Flash）；偏角 ±45，左负右正。
# ⚠️ 0x30/0x31 为 R2 车型专用；实车 X3（麦轮四驱）用差速转向（0x12 vx/vy/vz），保留仅为协议完整。
AKM_MIDDLE_MIN, AKM_MIDDLE_MAX = 60, 120
AKM_STEER_MAX = 45

FUNC_REQUEST_DATA = 0x50     # 请求数据 [function, param]
FUNC_VERSION = 0x51          # 读固件版本
FUNC_RESET_FLASH = 0xA0      # 恢复出厂

# 车型
CARTYPE_X3 = 0x01
CARTYPE_X3_PLUS = 0x02
CARTYPE_X1 = 0x04
CARTYPE_R2 = 0x05

# R2 阿克曼连续运动限幅（R2 车型专用；实车为 X3，见下）
R2_VX_LIMIT = 1.8
R2_VY_LIMIT = 0.045
R2_VZ_LIMIT = 3.0

# X3 麦轮四驱（2026-09-23 确认实车）：三轴独立，可横移；限幅按协议 xlsx 口径
X3_VX_LIMIT = 1.0
X3_VY_LIMIT = 1.0
X3_VZ_LIMIT = 5.0


def length_of(data_len: int) -> int:
    """LEN = 3 + len(DATA)。"""
    return 3 + int(data_len)


def checksum(length: int, func: int, data: bytes) -> int:
    """CHECKSUM = (LEN + FUNC + sum(DATA)) & 0xFF。"""
    return (length + func + sum(data)) & 0xFF


def build(func: int, data: bytes | List[int] = b"") -> bytes:
    """构造一帧下行数据。"""
    data = bytes(data)
    length = length_of(len(data))
    payload = bytes([length, func]) + data
    cs = checksum(length, func, data)
    return bytes([HEAD, DEVICE_ID]) + payload + bytes([cs])


# ---------------------------------------------------------------- 命令编码
def cmd_motor(m1: int, m2: int, m3: int, m4: int) -> bytes:
    """电机开环 PWM，取值 -100..100（127 表示保持上次速度）。"""
    vals = [127 if v == 127 else max(-100, min(100, int(v))) for v in (m1, m2, m3, m4)]
    return build(FUNC_MOTOR, bytes((v & 0xFF) for v in vals))


def cmd_car_run(state: int, speed: int, car_type: int = CARTYPE_R2, adjust: bool = False) -> bytes:
    """离散运动。state: 0停 1前 2后 3左移 4右移 5左转 6右转 7刹停。"""
    ct = car_type | (0x80 if adjust else 0x00)
    return build(FUNC_CAR_RUN, struct.pack("<bBh", ct, state & 0xFF, int(speed)))


def cmd_motion(vx: float, vy: float, vz: float, car_type: int = CARTYPE_R2) -> bytes:
    """连续运动（R2: vx±1.8 m/s, vy±0.045 m/s, vz±3 rad/s）。"""
    return build(
        FUNC_MOTION,
        struct.pack("<bhhh", car_type, int(vx * 1000), int(vy * 1000), int(vz * 1000)),
    )


def cmd_pid(kp: float, ki: float, kd: float, car_type: int = CARTYPE_R2,
            forever: bool = False, yaw: bool = False) -> bytes:
    """速度(0x13)/偏航(0x14) PID，kp/ki/kd ∈ [0,10]。"""
    state = 0x5F if forever else 0x00
    func = FUNC_SET_YAW_PID if yaw else FUNC_SET_MOTOR_PID
    return build(func, struct.pack("<hhhB", int(kp * 1000), int(ki * 1000), int(kd * 1000), state))


def cmd_car_type(car_type: int = CARTYPE_X3) -> bytes:
    """设置车型（0x15，写 Flash）。第二字节是协议规定的**验证码 0x5F**——
    不是"永久"标志（0x00 会被固件静默拒绝，2026-09-23 实测回读不变）。"""
    return build(FUNC_SET_CAR_TYPE, bytes([car_type & 0xFF, 0x5F]))


def cmd_akm_default_angle(angle: int, servo_id: int = 1, forever: bool = False) -> bytes:
    """阿克曼中位角 60..120（0x30）。中位=前轮竖直向前；forever(0x5F) 写 Flash，否则断电失效。"""
    angle = max(AKM_MIDDLE_MIN, min(AKM_MIDDLE_MAX, int(angle)))
    return build(FUNC_AKM_DEF_ANGLE, bytes([servo_id & 0xFF, angle, 0x5F if forever else 0x00]))


def cmd_akm_steer(angle: int, servo_id: int = 1, ctrl_car: bool = False) -> bytes:
    """阿克曼转向偏角 -45..45（0x31，左负右正）；ctrl_car(id|0x80) 同时调整左右电机速度。"""
    angle = max(-AKM_STEER_MAX, min(AKM_STEER_MAX, int(angle)))
    sid = (servo_id + 0x80) if ctrl_car else servo_id
    return build(FUNC_AKM_STEER_ANGLE, bytes([sid & 0xFF, angle & 0xFF]))


def cmd_beep(on_time_ms: int) -> bytes:
    return build(FUNC_BEEP, struct.pack("<h", int(on_time_ms)))


def cmd_rgb(r: int, g: int, b: int, led_id: int = 0xFF) -> bytes:
    """彩色灯带（0x05）：led_id 0-14 指定灯珠、0xFF=全部；r/g/b 0-255。关灯 = (0,0,0)。"""
    cl = lambda v: max(0, min(255, int(v)))  # noqa: E731
    return build(FUNC_RGB, bytes([led_id & 0xFF, cl(r), cl(g), cl(b)]))


def cmd_rgb_effect(effect: int, speed: int = 0xFF, parm: int = 0xFF) -> bytes:
    """灯带特效（0x06）：effect 0-6；speed 1-10 或 0xFF(不改)；parm 0-6 或 0xFF(不改)。"""
    return build(FUNC_RGB_EFFECT, bytes([effect & 0xFF, speed & 0xFF, parm & 0xFF]))


def cmd_auto_report(enable: bool, forever: bool = False) -> bytes:
    return build(FUNC_AUTO_REPORT, bytes([1 if enable else 0, 0x5F if forever else 0x00]))


def cmd_reset_state() -> bytes:
    return build(FUNC_RESET_STATE, bytes([0x5F]))


def cmd_request_data(function: int, param: int = 0) -> bytes:
    return build(FUNC_REQUEST_DATA, bytes([function & 0xFF, param & 0xFF]))


# ---------------------------------------------------------------- 帧解析
@dataclass
class Frame:
    func: int
    data: bytes
    raw: bytes

    def __str__(self) -> str:  # pragma: no cover - 调试用
        return f"Frame(func=0x{self.func:02X}, data={self.data.hex(' ')})"


class ProtocolError(ValueError):
    pass


def decode(frame: bytes) -> Frame:
    """解析一整帧（校验头、长度、校验和）。"""
    if len(frame) < 5:
        raise ProtocolError(f"帧过短: {len(frame)}")
    if frame[0] != HEAD or frame[1] not in (DEVICE_ID, REPORT_ID):
        raise ProtocolError(f"帧头错误: {frame[:2].hex(' ')}")
    length = frame[2]
    if length != len(frame) - 2:
        raise ProtocolError(f"长度不符: LEN={length}, 实际={len(frame) - 2}")
    func = frame[3]
    data = frame[4:-1]
    if length != length_of(len(data)):
        raise ProtocolError(f"长度字段与数据长度不符: LEN={length}, data={len(data)}")
    if checksum(length, func, data) != frame[-1]:
        raise ProtocolError(f"校验和错误: 期望 0x{checksum(length, func, data):02X}, 收到 0x{frame[-1]:02X}")
    return Frame(func=func, data=data, raw=bytes(frame))


def find_frame(buf: bytearray) -> Tuple[Optional[Frame], bytearray]:
    """从缓冲区头部尝试取出完整帧，返回 (Frame|None, 剩余缓冲)。

    找不到同步头则丢弃到下一个 0xFF；帧不完整则原样返回等待更多数据。
    """
    # 同步到 0xFF
    while len(buf) >= 1 and buf[0] != HEAD:
        del buf[0]
    if len(buf) < 2:
        return None, buf
    while len(buf) >= 2 and buf[1] not in (DEVICE_ID, REPORT_ID):
        del buf[0]
        while len(buf) >= 1 and buf[0] != HEAD:
            del buf[0]
        if len(buf) < 2:
            return None, buf
    if len(buf) < 3:
        return None, buf
    total = buf[2] + 2
    if len(buf) < total:
        return None, buf
    try:
        frame = decode(bytes(buf[:total]))
    except ProtocolError:
        del buf[0]
        return None, buf
    del buf[:total]
    return frame, buf


# ---------------------------------------------------------------- 上报解析
def parse_report(func: int, data: bytes) -> dict:
    """把上报帧解析成 Python 数值字典。"""
    if func == FUNC_REPORT_SPEED:
        vx, vy, vz, batt = struct.unpack("<hhhB", data[:7])
        return {"type": "speed", "vx": vx / 1000.0, "vy": vy / 1000.0,
                "vz": vz / 1000.0, "battery": batt}
    if func == FUNC_REPORT_MPU_RAW:
        g = struct.unpack("<hhhhhhhhh", data[:18])
        gyro_ratio = 1 / 3754.9   # ±500 dps
        accel_ratio = 1 / 1671.84  # ±2 g
        return {
            "type": "imu_raw",
            "gyro": (g[0] * gyro_ratio, g[1] * -gyro_ratio, g[2] * -gyro_ratio),
            "accel": (g[3] * accel_ratio, g[4] * accel_ratio, g[5] * accel_ratio),
            "mag": (g[6], g[7], g[8]),
        }
    if func == FUNC_REPORT_ICM_RAW:
        g = struct.unpack("<hhhhhhhhh", data[:18])
        ratio = 1 / 1000.0   # ICM20948: 原始/1000
        return {
            "type": "imu_raw",
            "gyro": (g[0] * ratio, g[1] * ratio, g[2] * ratio),
            "accel": (g[3] * ratio, g[4] * ratio, g[5] * ratio),
            "mag": (g[6] * ratio, g[7] * ratio, g[8] * ratio),
        }
    if func == FUNC_REPORT_IMU_ATT:
        # 实测定案（2026-09-23）：字段序 ROLL, PITCH, YAW（弧度 ×10000）。
        # xlsx 表头写"YAW,ROLL,PITCH"系误导——转车实测第 3 字段随旋转变化（=yaw）。
        roll, pitch, yaw = struct.unpack("<hhh", data[:6])
        return {"type": "attitude", "roll": roll / 10000.0,
                "pitch": pitch / 10000.0, "yaw": yaw / 10000.0}
    if func == FUNC_REPORT_ENCODER:
        m1, m2, m3, m4 = struct.unpack("<iiii", data[:16])
        return {"type": "encoder", "m1": m1, "m2": m2, "m3": m3, "m4": m4}
    if func == FUNC_VERSION:
        return {"type": "version", "high": data[0], "low": data[1],
                "version": data[0] + data[1] / 10.0}
    if func in (FUNC_SET_MOTOR_PID, FUNC_SET_YAW_PID) and len(data) >= 7 and data[0] == 0x01:
        # xlsx"返回当前的PID参数"：确认字节 0x01 + P/I/D（×1000，小端 int16）
        kp, ki, kd = struct.unpack("<hhh", data[1:7])
        return {"type": "motor_pid" if func == FUNC_SET_MOTOR_PID else "yaw_pid",
                "kp": kp / 1000.0, "ki": ki / 1000.0, "kd": kd / 1000.0}
    if func == FUNC_AKM_DEF_ANGLE:
        return {"type": "akm_default_angle", "id": data[0], "angle": data[1]}
    if func == FUNC_SET_CAR_TYPE:
        return {"type": "car_type", "car_type": data[0]}
    return {"type": "unknown", "func": func, "data": data.hex(" ")}
