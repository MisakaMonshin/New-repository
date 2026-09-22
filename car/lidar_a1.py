#!/usr/bin/env python3
"""自写 SLAMTEC A1（Yahboom SLAM A1 = rplidar A1M8）纯 Python 驱动。

协议严格对照官方 SDK（Slamtec/rplidar_sdk ``sl_lidar_cmd.h``，2026-09-22 逐位核对）：

* 串口 115200 8N1；``A5 20`` 进入扫描 → 7 字节应答描述符 ``A5 5A …`` →
  持续输出 5 字节测量节点 ``sl_lidar_response_measurement_node_t``（小端）::

      sl_u8  sync_quality       # bit0=S(圈首) bit1=S̄(互补校验) bits7-2=quality(0..63)
      sl_u16 angle_q6_checkbit  # bit0=checkbit(恒1) bits15..1=angle_q6（1/64°）
      sl_u16 distance_q2        # Q2 定点毫米（÷4 得 mm）

  还原：``angle_deg = angle_q6/64``、``dist_m = distance_q2/4/1000``。
  （旧版两处偏差已修正：distance_q2 直读当 mm → 距离 4 倍偏大；角度高低位
  拼反 → 扇区错乱。）
* 有效点：dist>0 且在 A1M8 官方量程 0.15–12 m 内；quality 只透传不过滤
  （深色物体回波弱、quality 低，但距离真实，避障不能丢）。
* 圈帧：遇 S 标志先把上一圈发布为一帧，S 样本本身归新圈。
* ``A5 25`` 停止。CP2102 适配器需 setDTR(False) 后扫描电机才转（实测）。

对外 API：``latest_frame() -> [(angle_rad, dist_m)]``，角度为雷达 raw 角
（随扫描方向递增）；车体系的安装偏角/镜像由上层处理（patrol ``--angle-offset``/``--flip``）。
"""
from __future__ import annotations

import glob
import math
import os
import threading
import time
from typing import Callable, List, Optional, Tuple

import serial

# A1M8 官方规格：量程 0.15–12 m
MIN_RANGE_M = 0.15
MAX_RANGE_M = 12.0
NODE_SIZE = 5

Point = Tuple[float, float]            # (angle_rad, dist_m)
RawPoint = Tuple[float, float, int]    # (angle_deg, dist_m, quality)


def node_synced(b: bytes | bytearray) -> bool:
    """节点对齐校验：S/S̄ 互补且 checkbit==1（官方 SYNCBIT/INVERTED/CHECKBIT 位）。"""
    s_flag, inv = b[0] & 1, (b[0] >> 1) & 1
    return s_flag != inv and (b[1] & 1) == 1


def is_start(b: bytes | bytearray) -> bool:
    """S 标志：新一圈的首节点。"""
    return (b[0] & 1) == 1


def decode_node(b: bytes | bytearray) -> RawPoint:
    """按官方位布局还原单节点（不做量程过滤）。"""
    b0, b1, b2, d0, d1 = b[0], b[1], b[2], b[3], b[4]
    quality = b0 >> 2
    angle_deg = ((((b2 << 8) | b1) >> 1) / 64.0) % 360.0
    dist_m = (d0 | (d1 << 8)) / 4.0 / 1000.0
    return angle_deg, dist_m, quality


class NodeStream:
    """字节流 → 单圈点帧。``feed()`` 返回期间闭合的帧（每帧为 RawPoint 列表）。"""

    def __init__(self) -> None:
        self._buf = bytearray()
        self._pts: List[RawPoint] = []
        self.resync_bytes = 0    # 为重新对齐丢弃的字节数（调试/统计用）

    def feed(self, chunk: bytes) -> List[List[RawPoint]]:
        frames: List[List[RawPoint]] = []
        self._buf += chunk
        while len(self._buf) >= NODE_SIZE:
            b = self._buf[:NODE_SIZE]
            if not node_synced(b):
                del self._buf[0]
                self.resync_bytes += 1
                continue
            del self._buf[:NODE_SIZE]
            if is_start(b) and self._pts:
                frames.append(self._pts)
                self._pts = []
            angle_deg, dist_m, quality = decode_node(b)
            if dist_m > 0.0 and MIN_RANGE_M <= dist_m <= MAX_RANGE_M:
                self._pts.append((angle_deg, dist_m, quality))
        return frames


class LidarA1:
    """扫描线程 + 单圈点云回调（Point = (angle_rad, dist_m)）。"""

    def __init__(self, port: str = "/dev/rplidar", baudrate: int = 115200,
                 invert_dtr: bool = False, debug: bool = False) -> None:
        self.ser = serial.Serial(port, baudrate, timeout=0.5)
        self._running = False
        self._lock = threading.Lock()
        self._frame: List[Point] = []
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

    def callback(self, fn: Callable[[List[Point]], None]) -> None:
        """注册单圈回调（与 latest_frame 同构：(angle_rad, dist_m)）。"""
        self._cb = fn  # type: ignore[attr-defined]

    def start(self) -> None:
        if self._running:
            return
        self.ser.setDTR(False)
        time.sleep(0.5)          # A1 + CP2102：DTR=False 后约 0.5s 再发 SCAN 才稳定出数据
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

    def latest_frame(self) -> List[Point]:
        with self._lock:
            return list(self._frame)

    # 底层
    def _loop(self) -> None:
        stream = NodeStream()
        first_dump = self._debug
        while self._running:
            try:
                chunk = self.ser.read(512)
            except Exception:  # noqa: BLE001
                break
            if first_dump and chunk:
                first_dump = False
                print(f"[lidar-dbg] 首包 {len(chunk)}B: {chunk[:24].hex(' ')}", flush=True)
            for raw_pts in stream.feed(chunk):
                pts = [(math.radians(a), d) for a, d, _ in raw_pts]
                with self._lock:
                    self._frame = pts
                if self._debug:
                    print(f"[lidar-dbg] 单圈发布 {len(pts)} 点", flush=True)
                cb = getattr(self, "_cb", None)
                if cb:
                    cb(pts)
            if self._debug and stream.resync_bytes and stream.resync_bytes % 200 < NODE_SIZE:
                print(f"[lidar-dbg] 已丢弃 {stream.resync_bytes}B", flush=True)
