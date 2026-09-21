#!/usr/bin/env python3
"""离线暴力破解 5 字节样本的角度字段布局（SLAMTEC A1）。

用连续合法采样的"相邻角位移应为常数（|d|≈0.6~1°）"作为判定，
在 byte 偏移/字序/位宽组合中找最优映射。
"""
from __future__ import annotations

import statistics
from pathlib import Path

data = Path(r"C:\Users\Lenovo\AppData\Local\Temp\opencode\lidar_raw.bin").read_bytes()[7:]
g = [data[5*k:5*k+5] for k in range(len(data)//5)]


def valid(t):
    b = t
    q = b[0] >> 2
    s, inv = b[0] & 1, (b[0] >> 1) & 1
    return q != 0 and (b[3] | (b[4] << 8)) != 0 and s != inv


valid_idx = [i for i, t in enumerate(g) if valid(t)]
print(f"合格样本 {len(valid_idx)} / {len(g)}")


def angle_of(t, spec):
    b = t
    shift_a, mask_a, src_a, shift_b, src_b = spec
    return ((b[src_a] & mask_a) << shift_a | (b[src_b] & 0xFF) >> shift_b) if False else (
        (((b[src_a] & mask_a) << shift_a) | (b[src_b] & 0xFF >> shift_b))
    )


best = []
candidate_specs = []
for src_a, mask_a in [(1, 0x7F), (1, 0x3F), (2, 0x7F), (2, 0x3F), (1, 0xFF), (2, 0xFF)]:
    for shift_a in range(0, 10):
        for src_b, shift_b in [(2, 0), (2, 1), (1, 1), (1, 0), (0, 0), (0, 1), (0, 2)]:
            if src_a == src_b:
                continue
            angles = []
            ok = True
            for i in valid_idx[:200]:
                raw = (((data[5*i+src_b] >> shift_b) | 0) << 0) | (((data[5*i+src_a] & mask_a) << shift_a))
                if raw >= 32768:
                    continue
                deg = raw * 0.25
            candidate_specs.append((src_a, mask_a, shift_a, src_b, shift_b))

# 循环角度差绝对方差衡量
results = []
for spec in candidate_specs[:4000]:
    degrees = []
    for i in valid_idx[:300]:
        src_a, mask_a, shift_a, src_b, shift_b = spec
        raw = (data[5*i+src_a] & mask_a) << shift_a | (data[5*i+src_b] >> shift_b)
        raw &= 0x3FFF  # 14 bits 上限封装
        degrees.append((raw * 0.25) % 360)
    if len(degrees) < 60:
        continue
    deltas = []
    for a, bdeg in zip(degrees, degrees[1:]):
        d = bdeg - a
        if d < -350: d += 360
        if d > 350: d -= 360
        deltas.append(d)
    if len(deltas) < 100:
        continue
    mean = statistics.mean(deltas)
    sd = statistics.pstdev(deltas)
    # 期望 ±0.5° 的恒定步进
    score = abs(mean)
    if 0.2 < abs(mean) <= 5 and statistics.pstdev(deltas) < 2.0:
        results.append((statistics.pstdev(deltas), abs(mean), spec, mean))
results.sort()
print(f"合格候选布局 {len(results)} 个，取 top5:")
for stdev_, mean, spec, _ in results[:5]:
    print(f"  std={stdev_:.3f} mean={mean:+.3f} spec={spec}")
