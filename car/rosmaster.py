"""基于串口的 Rosmaster R2 高层控制类。

与官方 ``Rosmaster_Lib`` 接口风格相近，但为**独立实现**：
串口帧编解码集中在 :mod:`car.protocol`，本类只负责收发、缓存后台上报数据。
"""
from __future__ import annotations

import threading
import time
from typing import Dict, Optional

import serial

from . import protocol as P


class Rosmaster:
    """ROSMASTER R2 阿克曼小车控制器。

    Parameters
    ----------
    port:
        串口设备，如 Windows ``"COM5"`` / 板端 ``"/dev/ttyUSB0"`` 或厂家软链 ``"/dev/myserial"``。
    car_type:
        车型，默认 ``protocol.CARTYPE_R2``。
    baudrate:
        固定 115200。
    delay:
        每条命令后的发送间隔（秒），避免 MCU 丢包。
    debug:
        打印收发帧。
    """

    def __init__(self, port: str = "/dev/myserial", car_type: int = P.CARTYPE_X3,
                 baudrate: int = 115200, delay: float = 0.002, debug: bool = False,
                 turn_rate: float = 1.2):
        self.ser = serial.Serial(port, baudrate, timeout=0.05)
        self.car_type = car_type
        self.turn_rate = turn_rate   # steer=±45 时对应的 vz(rad/s)，X3 差速转向强度
        self.delay = delay
        self.debug = debug
        self._rx: Dict[str, object] = {}
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None

    # ------------------------------------------------------------ 底层收发
    def _write(self, frame: bytes) -> None:
        if self.debug:
            print("TX", frame.hex(" "))
        self.ser.write(frame)
        time.sleep(self.delay)

    def start_receive(self) -> None:
        """启动后台接收线程，缓存上报的传感器数据。"""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._receive_loop, name="rosmaster-rx", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._thread:
            self._thread.join(timeout=1.0)
        self._write(P.cmd_reset_state())

    def close(self) -> None:
        self._running = False
        try:
            self.ser.close()
        except Exception:  # noqa: BLE001
            pass

    def _receive_loop(self) -> None:
        buf = bytearray()
        while self._running:
            try:
                chunk = self.ser.read(64)
                if chunk:
                    buf.extend(chunk)
            except Exception:  # noqa: BLE001  —— 退出竞态时 recv 线程直接自杀
                break
            while True:
                frame, buf = P.find_frame(buf)
                if frame is None:
                    break
                if self.debug:
                    print("RX", frame.raw.hex(" "))
                try:
                    rep = P.parse_report(frame.func, frame.data)
                except Exception as exc:  # noqa: BLE001
                    if self.debug:
                        print("parse error:", exc)
                    continue
                with self._lock:
                    self._rx[rep["type"]] = rep

    # ------------------------------------------------------------ 配置
    def set_car_type(self, car_type: int = P.CARTYPE_X3) -> None:
        """设置车型（0x15，验证码 0x5F 固定，写 Flash）。"""
        self._write(P.cmd_car_type(car_type))

    def set_auto_report(self, enable: bool, forever: bool = False) -> None:
        self._write(P.cmd_auto_report(enable, forever))

    def set_pid(self, kp: float, ki: float, kd: float, forever: bool = False, yaw: bool = False) -> None:
        self._write(P.cmd_pid(kp, ki, kd, self.car_type, forever, yaw))

    # ------------------------------------------------------------ 运动控制
    def set_motor(self, m1: int, m2: int, m3: int, m4: int) -> None:
        """四路电机开环 PWM（-100..100）。R2 仅 M1/M2 为驱动轮。"""
        self._write(P.cmd_motor(m1, m2, m3, m4))

    def set_car_run(self, state: int, speed: int, adjust: bool = False) -> None:
        self._write(P.cmd_car_run(state, speed, self.car_type, adjust))

    def set_car_motion(self, vx: float, vy: float, vz: float) -> None:
        """连续运动（编码器闭环）：0x12 vx/vy/vz（X3 三轴独立）。"""
        self._write(P.cmd_motion(vx, vy, vz, self.car_type))

    # ------------------------------------------------------------ X3 麦轮运动
    def drive_arc(self, speed: int, steer: float = 0.0) -> None:
        """差速行进（单条 0x12）：speed ±100 → vx(m/s)；steer ±45 → vz（负=左、正=右）。"""
        s = max(-100, min(100, int(speed)))
        vx = (s / 100.0) * P.X3_VX_LIMIT
        vz = max(-P.X3_VZ_LIMIT, min(P.X3_VZ_LIMIT, steer / 45.0 * self.turn_rate))
        self.set_car_motion(vx, 0.0, vz)

    def rotate(self, steer: float) -> None:
        """原地旋转：steer ±45 → vz（负=左、正=右）。"""
        vz = max(-P.X3_VZ_LIMIT, min(P.X3_VZ_LIMIT, steer / 45.0 * self.turn_rate))
        self.set_car_motion(0.0, 0.0, vz)

    def strafe(self, speed: int) -> None:
        """麦轮横移（X3 专属）：speed 正=右移、负=左移。"""
        s = max(-100, min(100, int(speed)))
        vy = (s / 100.0) * P.X3_VY_LIMIT
        self.set_car_motion(0.0, vy, 0.0)

    def set_akm_default_angle(self, angle: int, forever: bool = False) -> None:
        self._write(P.cmd_akm_default_angle(angle, forever=forever))

    def set_akm_steering_angle(self, angle: int, ctrl_car: bool = False) -> None:
        """阿克曼转向偏角 -45..45（左负右正）。"""
        self._write(P.cmd_akm_steer(angle, ctrl_car=ctrl_car))

    def stop_motion(self) -> None:
        self._write(P.cmd_car_run(0, 0, self.car_type))

    def reset_car_state(self) -> None:
        """复位状态：停车+关灯+关蜂鸣器（0x0F）。"""
        self._write(P.cmd_reset_state())

    def beep(self, on_time_ms: int = 1) -> None:
        self._write(P.cmd_beep(on_time_ms))

    # ------------------------------------------------------------ 灯光
    def set_rgb(self, r: int, g: int, b: int, led_id: int = 0xFF) -> None:
        """彩色灯带（0x05）：led_id=0xFF 全部灯珠；开灯 (255,255,255)、关灯 (0,0,0)。"""
        self._write(P.cmd_rgb(r, g, b, led_id))

    def rgb_effect(self, effect: int, speed: int = 0xFF, parm: int = 0xFF) -> None:
        """灯带特效（0x06）：effect 0-6。"""
        self._write(P.cmd_rgb_effect(effect, speed, parm))

    # ------------------------------------------------------------ 读取缓存
    def read(self, key: str, default=None):
        with self._lock:
            return self._rx.get(key, default)

    def get_battery_voltage(self) -> int:
        return int(self.read("speed", {}).get("battery", 0))

    def get_motion_data(self):
        s = self.read("speed", {})
        return s.get("vx", 0.0), s.get("vy", 0.0), s.get("vz", 0.0)

    def get_motor_encoder(self):
        """四槽编码器累计脉冲。注意：09-22 曾测得 M2/M4 活跃、M1/M3 跳变——
        那是 X3 车体被强制 R2 模式只驱动两轮造成的拖曳假象；车型=X3 四轮驱动后
        四槽应均有效，闭环前先跑 tools/motor_census.py 复测通道↔轮位映射。"""
        e = self.read("encoder", {})
        return e.get("m1", 0), e.get("m2", 0), e.get("m3", 0), e.get("m4", 0)

    def get_imu_attitude(self):
        a = self.read("attitude", {})
        return a.get("roll", 0.0), a.get("pitch", 0.0), a.get("yaw", 0.0)

    # ------------------------------------------------------------ 主动请求
    def request(self, function: int, param: int = 0) -> None:
        """请求某类数据上报（0x50），结果进缓存。"""
        self._write(P.cmd_request_data(function, param))

    def wait_for(self, key: str, timeout: float = 0.6):
        """等待缓存中出现某类数据。"""
        deadline = time.time() + timeout
        while time.time() < deadline:
            with self._lock:
                if key in self._rx:
                    return self._rx[key]
            time.sleep(0.01)
        return None

    def get_version(self, timeout: float = 0.6) -> float:
        """读固件版本（返回值 = major + minor/10）。"""
        self.request(P.FUNC_VERSION)
        rep = self.wait_for("version", timeout)
        return float(rep["version"]) if rep else -1.0

    def get_akm_default_angle(self, timeout: float = 0.6):
        self.request(P.FUNC_AKM_DEF_ANGLE, 1)
        rep = self.wait_for("akm_default_angle", timeout)
        return int(rep["angle"]) if rep else -1

    def __enter__(self) -> "Rosmaster":
        return self

    def __exit__(self, *exc) -> None:
        self.stop()
        self.close()
