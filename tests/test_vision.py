"""视觉巡线离线单测（合成图像，无需摄像头）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402

from car.vision import line_follow as lf  # noqa: E402


def _scene(bar_x_center: int, w: int = 320, h: int = 240, bar_w: int = 40):
    img = np.full((h, w, 3), 255, np.uint8)          # 白底
    x0 = max(0, bar_x_center - bar_w // 2)
    img[:, x0:x0 + bar_w] = 0                        # 黑线
    return img


def test_center_error_near_zero():
    err, _ = lf.line_error(_scene(160), roi=(0.4, 1.0))
    assert err is not None and abs(err) < 0.05, err


def test_left_of_center_negative():
    err_l, _ = lf.line_error(_scene(80), roi=(0.4, 1.0))
    err_c, _ = lf.line_error(_scene(160), roi=(0.4, 1.0))
    assert err_l is not None and err_l < err_c - 0.2, (err_l, err_c)


def test_right_of_center_positive():
    err_r, _ = lf.line_error(_scene(240), roi=(0.4, 1.0))
    assert err_r is not None and err_r > 0.3, err_r


def test_no_line_returns_none():
    img = np.full((240, 320, 3), 255, np.uint8)
    err, info = lf.line_error(img, roi=(0.4, 1.0))
    assert err is None and info["area"] == 0


def test_pid_sign_and_limit():
    pid = lf.PID(kp=1.0, out_limit=0.5)
    out = pid.update(1.0)
    assert 0 < out <= 0.5
    out_neg = pid.update(-1.0)
    assert -0.5 <= out_neg < 0


def test_steering_vz_slows_on_error():
    pid = lf.PID(kp=1.0)
    vx_center, _ = lf.steering_vz(0.0, pid, base_vx=0.3)
    pid.reset()
    vx_edge, _ = lf.steering_vz(1.0, pid, base_vx=0.3)
    assert vx_edge < vx_center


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
