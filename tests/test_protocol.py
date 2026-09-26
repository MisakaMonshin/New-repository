"""protocol.py 离线单元测试（无需真实硬件）。

可作为脚本直接运行：``python tests/test_protocol.py``；
也兼容 pytest：``python -m pytest tests``。
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from car import protocol as P  # noqa: E402


def test_request_data_vector():
    frame = P.build(P.FUNC_REQUEST_DATA, bytes([0x0A, 0x00]))
    assert frame == bytes([0xFF, 0xFC, 0x05, 0x50, 0x0A, 0x00, 0x5F]), frame.hex(" ")


def test_motor_vector():
    frame = P.cmd_motor(100, -100, 0, 0)
    assert frame == bytes([0xFF, 0xFC, 0x07, 0x10, 0x64, 0x9C, 0x00, 0x00, 0x17]), frame.hex(" ")


def test_car_type_vector():
    frame = P.cmd_car_type(P.CARTYPE_R2)
    assert frame == bytes([0xFF, 0xFC, 0x05, 0x15, 0x05, 0x5F, 0x7E]), frame.hex(" ")
    x3 = P.cmd_car_type(P.CARTYPE_X3)      # 0x15 第二字节是验证码 0x5F，永远如此
    assert x3 == bytes([0xFF, 0xFC, 0x05, 0x15, 0x01, 0x5F, 0x7A]), x3.hex(" ")


def test_akm_steer_vector():
    frame = P.cmd_akm_steer(0)
    assert frame == bytes([0xFF, 0xFC, 0x05, 0x31, 0x01, 0x00, 0x37]), frame.hex(" ")


def test_checksum_formula():
    frame = P.cmd_motion(1.0, 0.0, 0.0)
    length = frame[2]
    func = frame[3]
    data = frame[4:-1]
    assert length == len(frame) - 2
    assert frame[-1] == (length + func + sum(data)) & 0xFF


def test_roundtrip_decode():
    for frame in (
        P.cmd_motor(10, 20, 30, 40),
        P.cmd_car_run(1, 50),
        P.cmd_motion(-0.5, 0.0, 1.0),
        P.cmd_beep(1000),
        P.cmd_auto_report(True),
        P.cmd_reset_state(),
        P.cmd_akm_default_angle(90),
        P.cmd_pid(1.0, 0.5, 0.1),
    ):
        f = P.decode(frame)
        assert f.func == frame[3]
        assert f.data == frame[4:-1]
        assert f.raw == frame


def test_decode_rejects_bad_checksum():
    frame = bytearray(P.cmd_motor(0, 0, 0, 0))
    frame[-1] ^= 0xFF
    try:
        P.decode(bytes(frame))
    except P.ProtocolError:
        return
    raise AssertionError("应因校验和错误而抛 ProtocolError")


def test_decode_rejects_bad_length():
    frame = bytearray(P.cmd_motor(0, 0, 0, 0))
    frame[2] += 1
    try:
        P.decode(bytes(frame))
    except P.ProtocolError:
        return
    raise AssertionError("应因长度不符而抛 ProtocolError")


def test_find_frame_streaming():
    good = P.cmd_motor(1, 2, 3, 4)
    buf = bytearray(b"\x00\x13" + good[:4])       # 噪声 + 半帧
    frame, buf = P.find_frame(buf)
    assert frame is None, "半帧不应解析成功"
    buf += good[4:]                                # 补齐
    frame, buf = P.find_frame(buf)
    assert frame is not None and frame.func == P.FUNC_MOTOR
    assert len(buf) == 0


def test_parse_report_encoder():
    data = struct.pack("<iiii", 100, -200, 300, -400)
    rep = P.parse_report(P.FUNC_REPORT_ENCODER, data)
    assert rep["type"] == "encoder"
    assert rep["m1"] == 100 and rep["m2"] == -200 and rep["m4"] == -400


def test_parse_report_attitude():
    # 实测定案：字段序 ROLL, PITCH, YAW（xlsx 表头误导，勿信）
    data = struct.pack("<hhh", 12345, -6789, 9000)
    rep = P.parse_report(P.FUNC_REPORT_IMU_ATT, data)
    assert rep["type"] == "attitude"
    assert abs(rep["roll"] - 1.2345) < 1e-9
    assert abs(rep["pitch"] + 0.6789) < 1e-9
    assert abs(rep["yaw"] - 0.9) < 1e-9


def test_rgb_vector():
    frame = P.cmd_rgb(255, 255, 255)
    assert frame == bytes([0xFF, 0xFC, 0x07, 0x05, 0xFF, 0xFF, 0xFF, 0xFF, 0x08]), frame.hex(" ")
    off = P.cmd_rgb(0, 0, 0)
    assert off[4:8] == bytes([0xFF, 0, 0, 0])


def test_akm_steer_clamped_to_45():
    f = P.decode(P.cmd_akm_steer(60))
    assert f.data[1] == 45
    f = P.decode(P.cmd_akm_steer(-60))
    assert f.data[1] == (-45) & 0xFF


def test_parse_report_pid():
    data = struct.pack("<Bhhh", 0x01, 1500, 200, 10)   # 确认字节 + P/I/D(×1000)
    rep = P.parse_report(P.FUNC_SET_MOTOR_PID, data)
    assert rep["type"] == "motor_pid"
    assert abs(rep["kp"] - 1.5) < 1e-9 and abs(rep["ki"] - 0.2) < 1e-9


def test_parse_report_speed():
    data = struct.pack("<hhhB", 1500, -500, 0, 127)
    rep = P.parse_report(P.FUNC_REPORT_SPEED, data)
    assert rep["type"] == "speed"
    assert abs(rep["vx"] - 1.5) < 1e-9 and abs(rep["vy"] + 0.5) < 1e-9
    assert rep["battery"] == 127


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
