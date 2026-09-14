"""HSV 巡线（独立实现）：ROI 内找线中心 → 归一化偏差 → PID 转向。

流程与 yahboom 教程思路一致（选色→求线心→PID），但为自写实现，可直接离线
用图片/视频调参，上车后只需改阈值与 ROI。
"""
from __future__ import annotations

from typing import Dict, Optional, Tuple

import cv2
import numpy as np

# 预设 HSV 阈值（OpenCV: H∈[0,180], S,V∈[0,255]）
HSV_BLACK_LINE = ((0, 0, 0), (180, 255, 80))      # 深色线（浅色地面）
HSV_RED_LINE = ((0, 80, 80), (10, 255, 255))       # 红线段1
HSV_RED_LINE2 = ((170, 80, 80), (180, 255, 255))   # 红线段2（H 环绕）


class PID:
    """离散位置式 PID（带积分限幅与输出限幅）。"""

    def __init__(self, kp: float, ki: float = 0.0, kd: float = 0.0,
                 out_limit: float = 1.0, integral_limit: float = 1.0):
        self.kp, self.ki, self.kd = kp, ki, kd
        self.out_limit = out_limit
        self.integral_limit = integral_limit
        self.integral = 0.0
        self.prev = 0.0

    def update(self, error: float, dt: float = 1.0) -> float:
        if dt <= 0:
            dt = 1e-3
        self.integral += error * dt
        self.integral = max(-self.integral_limit, min(self.integral_limit, self.integral))
        deriv = (error - self.prev) / dt
        out = self.kp * error + self.ki * self.integral + self.kd * deriv
        self.prev = error
        return max(-self.out_limit, min(self.out_limit, out))

    def reset(self) -> None:
        self.integral = 0.0
        self.prev = 0.0


def line_mask(frame_bgr: np.ndarray, hsv_lower, hsv_upper, roi=(0.4, 1.0)) -> np.ndarray:
    """返回 ROI 内的线路二值掩膜（uint8，0/255）。"""
    h = frame_bgr.shape[0]
    y0, y1 = int(h * roi[0]), int(h * roi[1])
    roi_img = frame_bgr[y0:y1, :]
    hsv = cv2.cvtColor(roi_img, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array(hsv_lower, np.uint8), np.array(hsv_upper, np.uint8))
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    return mask


def line_error(frame_bgr: np.ndarray, hsv_lower=HSV_BLACK_LINE[0], hsv_upper=HSV_BLACK_LINE[1],
               roi=(0.4, 1.0)) -> Tuple[Optional[float], Dict]:
    """计算横向偏差：-1 最左，0 居中，+1 最右；找不到线返回 (None, info)。"""
    mask = line_mask(frame_bgr, hsv_lower, hsv_upper, roi)
    w = mask.shape[1]
    m = cv2.moments(mask, binaryImage=True)
    info = {"area": int(m["m00"]), "mask": mask}
    if m["m00"] <= 1e-6:
        return None, info
    cx = m["m10"] / m["m00"]
    error = (cx / w - 0.5) * 2.0
    info["cx"] = float(cx)
    return float(max(-1.0, min(1.0, error))), info


def steering_vz(error: float, pid: PID, base_vx: float = 0.3, vz_limit: float = 1.0) -> Tuple[float, float]:
    """由偏差得到 (vx, vz)。偏差越大越减速（简单策略）。"""
    turn = pid.update(error)
    slow = max(0.35, 1.0 - 0.5 * abs(error))
    return base_vx * slow, turn * vz_limit
