"""render3d testleri. pytest ile ya da düz çalıştırılır:
    python -m pytest tests/test_render3d.py
    python tests/test_render3d.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.render3d.math3d import (  # noqa: E402
    normalize, rotate_x, rotate_y, rotate_z, translate, compose, transform_points,
    look_at, project_perspective, project_orthographic,
)

CENTER = (135, 240)


# ---------------------------------------------------------------- aşama 1: matematik
def test_normalize():
    assert np.allclose(normalize([3, 0, 4]), [0.6, 0, 0.8])
    assert np.allclose(normalize([0, 0, 0]), [0, 0, 0])  # sıfır vektör çökmez


def test_rotate_y_90():
    # (1,0,0) y ekseninde 90° dönünce (0,0,-1)'e gider
    p = transform_points(rotate_y(np.pi / 2), [1, 0, 0])[0]
    assert np.allclose(p, [0, 0, -1])


def test_rotate_x_and_z_90():
    assert np.allclose(transform_points(rotate_x(np.pi / 2), [0, 1, 0])[0], [0, 0, 1])
    assert np.allclose(transform_points(rotate_z(np.pi / 2), [1, 0, 0])[0], [0, 1, 0])


def test_rotation_keeps_length():
    m = rotate_x(0.3) @ rotate_y(1.1) @ rotate_z(-0.7)
    assert np.allclose(m @ m.T, np.eye(3))  # döndürme uzunluk ve açı bozmaz


def test_compose_order():
    # compose(T, R): önce döndür, sonra kaydır
    m = compose(translate([10, 0, 0]), rotate_y(np.pi / 2))
    assert np.allclose(transform_points(m, [1, 0, 0])[0], [10, 0, -1])


def test_look_at_puts_target_in_front():
    view = look_at(eye=(0, 0, -5), target=(0, 0, 0))
    assert np.allclose(transform_points(view, [0, 0, 0])[0], [0, 0, 5])
    # yukarı bakarken bile çökmesin
    view = look_at(eye=(0, -5, 0), target=(0, 0, 0))
    assert np.allclose(transform_points(view, [0, 0, 0])[0], [0, 0, 5])


def test_perspective_half_size_at_double_distance():
    # 4 birim genişliğinde çubuk, focal 100: z=4'te 100 px, z=8'de 50 px
    near_bar = np.array([[-2, 0, 4], [2, 0, 4]])
    far_bar = np.array([[-2, 0, 8], [2, 0, 8]])
    xy1, _ = project_perspective(near_bar, 100, CENTER)
    xy2, _ = project_perspective(far_bar, 100, CENTER)
    w1, w2 = xy1[1, 0] - xy1[0, 0], xy2[1, 0] - xy2[0, 0]
    assert (w1, w2) == (100, 50)


def test_screen_y_goes_down():
    xy, _ = project_perspective([[0, 1, 5]], 100, CENTER)
    assert xy[0, 1] < CENTER[1]  # yukarıdaki nokta ekranda daha küçük y
    assert xy.dtype.kind == "i"


def test_orthographic_ignores_distance():
    a, _ = project_orthographic([[-2, 0, 4], [2, 0, 4]], 10, CENTER)
    b, _ = project_orthographic([[-2, 0, 40], [2, 0, 40]], 10, CENTER)
    assert np.array_equal(a, b)


def test_behind_camera_is_culled():
    pts = [[0, 0, 5], [0, 0, 0], [1, 1, -3], [0, 0, 0.05]]
    with np.errstate(all="raise"):  # sıfıra bölme olursa hata fırlatır
        xy, ok = project_perspective(pts, 100, CENTER)
    assert ok.tolist() == [True, False, False, False]
    assert np.isfinite(xy).all()


# ---------------------------------------------------------------- düz çalıştırma
if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"ok    {name}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"FAIL  {name}: {e!r}")
    print(f"\n{len(tests) - failed}/{len(tests)} geçti")
    sys.exit(1 if failed else 0)
