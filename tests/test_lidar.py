"""lidar_a1.py 官方协议解析离线单测（无需真实雷达）。

可作为脚本直接运行：``python tests/test_lidar.py``；兼容 pytest。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from car.lidar_a1 import (  # noqa: E402
    NodeStream,
    decode_node,
    node_synced,
)


def make_node(angle_deg, dist_m, quality=30, s=0, checkbit=1, s_inv=None):
    """按官方 sl_lidar_response_measurement_node_t 位布局造 5 字节节点。"""
    angle_q6 = int(round(angle_deg * 64)) & 0x7FFF
    word = (angle_q6 << 1) | (checkbit & 1)
    inv = (1 - s) if s_inv is None else s_inv
    b0 = ((quality & 0x3F) << 2) | ((inv & 1) << 1) | (s & 1)
    dist_q2 = int(round(dist_m * 1000 * 4)) & 0xFFFF
    return bytes([b0, word & 0xFF, (word >> 8) & 0xFF,
                  dist_q2 & 0xFF, (dist_q2 >> 8) & 0xFF])


def test_decode_roundtrip():
    a, d, q = decode_node(make_node(30.0, 1.0))
    assert abs(a - 30.0) < 0.02, a
    assert abs(d - 1.0) < 1e-3, d
    assert q == 30


def test_distance_q2_is_quarter_mm():
    # 官方 distance_q2 为 Q2 定点：raw 41340 → 10.335 m（旧版直读会误报 41.34 m）
    dist_q2 = 41340
    b = bytes([0x7C, 0x01, 0x00, dist_q2 & 0xFF, (dist_q2 >> 8) & 0xFF])
    _, d, _ = decode_node(b)
    assert abs(d - 10.335) < 1e-6, d


def test_angle_15bit_assembly():
    # 官方 angle_q6 = (b1>>1) | (b2<<7)：含 >255° 需要高字节的角
    for deg in (0.0, 1.33, 90.0, 270.5, 359.98):
        a, _, _ = decode_node(make_node(deg, 2.0))
        assert abs(a - deg) < 0.02, (deg, a)


def test_node_synced_validation():
    assert node_synced(make_node(10, 1.0, s=1))
    assert node_synced(make_node(10, 1.0, s=0))
    assert not node_synced(make_node(10, 1.0, s=1, s_inv=1))   # S/S̄ 同值非法
    assert not node_synced(make_node(10, 1.0, s=0, s_inv=0))
    assert not node_synced(make_node(10, 1.0, checkbit=0))     # checkbit 必须为 1


def test_stream_frames():
    st = NodeStream()
    data = (make_node(0.0, 1.0, s=1)      # 圈1 起点
            + make_node(1.3, 1.0)         # 圈1 点
            + make_node(2.6, 1.0, s=1)    # 圈2 起点 → 关闭圈1（2 点）
            + make_node(3.9, 1.0))        # 圈2 点
    frames = st.feed(data)
    assert len(frames) == 1
    assert len(frames[0]) == 2
    frames = st.feed(make_node(5.2, 1.0, s=1))   # 圈3 起点 → 关闭圈2（2 点）
    assert len(frames) == 1 and len(frames[0]) == 2


def test_stream_range_filter():
    st = NodeStream()
    frames = st.feed(make_node(0.0, 1.0, s=1)
                     + make_node(1.0, 0.0)      # 无回波 → 丢
                     + make_node(2.0, 0.10)     # 低于官方下限 0.15 m → 丢
                     + make_node(3.0, 13.0)     # 超官方上限 12 m → 丢（u16 Q2 可表示到 16.38m）
                     + make_node(4.0, 1.0, s=1))  # 圈界 → 圈1 只含 1 点
    assert len(frames) == 1
    assert len(frames[0]) == 1


def test_stream_keeps_low_quality_points():
    # 深色物体 quality=0 但距离真实：不得过滤（否则避障漏检深色障碍）
    st = NodeStream()
    frames = st.feed(make_node(0.0, 0.8, quality=0, s=1)
                     + make_node(1.3, 0.8, quality=0, s=1))
    assert len(frames) == 1 and len(frames[0]) == 1
    assert frames[0][0][1] == 0.8


def test_stream_resync_on_noise():
    st = NodeStream()
    frames = st.feed(b"\x00\x00\x00"                    # 噪声（任意偏移下都不同步）
                     + make_node(0.0, 1.0, s=1)         # 好节点1
                     + make_node(1.3, 1.0, s=1))        # 好节点2 → 关闭圈1
    assert len(frames) == 1 and len(frames[0]) == 1
    assert st.resync_bytes == 3


def _run_all():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"PASS  {fn.__name__}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"FAIL  {fn.__name__}: {exc!r}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(_run_all())
