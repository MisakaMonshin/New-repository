"""gamepad_drive 事件解析离线单测（无需真实手柄）。"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from car.gamepad_drive import parse_js_event  # noqa: E402


def test_parse_axis_event():
    b = struct.pack("<IhBB", 12345, -32767, 2, 1)
    typ, num, val = parse_js_event(b)
    assert typ == 2 and num == 1 and val == -32767


def test_parse_button_event():
    b = struct.pack("<IhBB", 999, 1, 1, 0)
    typ, num, val = parse_js_event(b)
    assert typ == 1 and num == 0 and val == 1


def test_parse_short_buffer():
    assert parse_js_event(b"\x00\x01") is None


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
