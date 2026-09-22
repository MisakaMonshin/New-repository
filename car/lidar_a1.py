#!/usr/bin/env python3
"""自写 SLAMTEC A1（Yahboom SLAM A1 = rplidar）纯 Python 驱动。

协议要点（自筹试验 + SLAMTEC 官方协议 v2.4 推定）：
  串口 115200；byte0=quality(6)+S̄(bit1)+S(bit0)（S != S̄）；
  b1 = 角度低位 7 bits(bit7..1) + 校验C=1(bit0)；
  b2 = 角度高 7 bits；b3/b4 = 距离 mm(小端)。
  角度单位：raw / 64 度。DTR=False 时转扫描电机（CP2102 不转电机）。
"""
from __future__ import annotations

import glob
import math
import os
import threading
import time
from typing import Callable, List, Optional, Tuple

import serial


class LidarA1:
    """扫描线程 + 单圈点云回调（angle(radians, 顺时针), dist_m）。"""

    def __init__(self, port: str = "/dev/rplidar", baudrate: int = 115200,
                 invert_dtr: bool = False, debug: bool = False) -> None:
        self.ser = serial.Serial(port, baudrate, timeout=0.5)
        self._running = False
        self._lock = threading.Lock()
        self._frame: List[Tuple[float, float]] = []
        self._thread: Optional[threading.Thread] = None
        self._debug = debug

    @staticmethod
    def find_port() -> Optional[str]:
        for cand in ("/dev/rplidar", "/dev/ttyUSB0"):
            if glob.glob(f"{cand}*") or os.path.exists(cand):
                return cand
        for p in sorted(glob.glob("/dev/ttyUSB*")):
            return p
        return None

    def callback(self, fn: Callable[[List[Tuple[float, float]]], None]) -> None:
        """注册单圈回调。"""
        self._cb = fn  # type: ignore[attr-defined]

    def start(self) -> None:
        if self._running:
            return
        self.ser.setDTR(False)
        time.sleep(0.5)          # A1：DTR=False 后约 0.5s 再发 SCAN 才稳定出数据
        self.ser.write(b"\xA5\x20")
        time.sleep(0.2)
        self._running = True
        self._thread = threading.Thread(target=self._loop, name="rplidar", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        try:
            self.ser.write(b"\xA5\x25")
        except Exception:  # noqa: BLE001
            pass
        if self._thread:
            self._thread.join(timeout=1.0)
        self.ser.close()

    def latest_frame(self) -> List[Tuple[float, float]]:
        with self._lock:
            return list(self._frame)

    # 底层
    def _loop(self) -> None:
        buf = bytearray()
        points: List[Tuple[float, float]] = []
        first_dump = self._debug
        reject = 0
        while self._running:
            try:
                chunk = self.ser.read(512)
            except Exception:  # noqa: BLE001
                break
            if first_dump and chunk:
                first_dump = False
                print(f"[lidar-dbg] 首包 {len(chunk)}B: {chunk[:24].hex(' ')}", flush=True)
            buf += chunk
            while len(buf) >= 7 and bytes(buf[:2]) == b"\xA5\x5A":
                del buf[:7]
            while len(buf) >= 5:
                b0, b1, b2, d0, d1 = buf[:5]
                quality = b0 >> 2
                s_flag, inv = b0 & 1, (b0 >> 1) & 1   # S=bit0，S̄=bit1（实测校准）
                chk = b1 & 1
                if not (s_flag != inv and chk == 1):
                    del buf[:1]
                    reject += 1
                    if self._debug and reject % 200 == 0:
                        print(f"[lidar-dbg] 已丢弃 {reject}B", flush=True)
                    continue
                angle = (((b1 & 0x7F) << 7) | (b2 & 0x7F)) / 64.0
                dist = d0 | (d1 << 8)
                del buf[:5]

                def _publish():
                    """换帧：把累积点发布到 _frame（S 标志=新圈开始）。"""
                    with self._lock:
                        self._frame = [(a * math.pi / 180.0, d / 1000.0) for a, d in points]
                        pts = list(points)
                    points.clear()
                    cb = getattr(self, "_cb", None)
                    if cb:
                        cb(pts)

                if s_flag:
                    _publish()
                    if self._debug and self._frame:
                        print(f"[lidar-dbg] 单圈发布 {len(self._frame)} 点", flush=True)
                if quality == 0 or dist == 0:
                    continue
                points.append((angle, dist))
