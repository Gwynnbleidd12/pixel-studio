"""render3d testleri. pytest ile ya da düz çalıştırılır:
    python -m pytest tests/test_render3d.py
    python tests/test_render3d.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image  # noqa: E402

from engine.pixelkit import pal  # noqa: E402
from engine.render3d.math3d import (  # noqa: E402
    normalize, rotate_x, rotate_y, rotate_z, translate, compose, transform_points,
    look_at, project_perspective, project_orthographic, Camera,
)
from engine.render3d.mesh import (  # noqa: E402
    Mesh, make_cube, make_pyramid, make_plane, load_obj, draw_wireframe,
)

CENTER = (135, 240)
DATA = Path(__file__).resolve().parent / "data"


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


# ---------------------------------------------------------------- aşama 2: mesh
def _faces_point_outward(mesh):
    """Her üçgenin cross(b-a, c-a) normali, merkezden yüze giden yönle aynı tarafta mı?"""
    v, c = mesh.vertices, mesh.vertices.mean(axis=0)
    for a, b, d in mesh.faces:
        n = np.cross(v[b] - v[a], v[d] - v[a])
        if np.dot(n, (v[a] + v[b] + v[d]) / 3 - c) <= 0:
            return False
    return True


def test_cube_counts():
    m = make_cube(2)
    assert (len(m.vertices), len(m.faces), len(m.edges)) == (8, 12, 12)


def test_pyramid_and_plane_counts():
    py = make_pyramid(2)
    assert (len(py.vertices), len(py.faces), len(py.edges)) == (5, 6, 8)
    pl = make_plane(4, 2)
    assert (len(pl.vertices), len(pl.faces), len(pl.edges)) == (4, 2, 4)
    assert np.ptp(pl.vertices[:, 0]) == 4 and np.ptp(pl.vertices[:, 2]) == 2


def test_faces_point_outward():
    assert _faces_point_outward(make_cube(2))
    assert _faces_point_outward(make_pyramid(2))
    v = make_plane(2, 2).vertices
    a, b, c = make_plane(2, 2).faces[0]
    assert np.cross(v[b] - v[a], v[c] - v[a])[1] > 0   # düzlem yukarı bakar


def test_edges_derived_from_triangles():
    m = Mesh([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]], [[0, 1, 2], [1, 3, 2]])
    assert len(m.edges) == 5   # paylaşılan 1-2 kenarı bir kez sayılır


def test_obj_quads_split_into_triangles():
    m = load_obj(DATA / "quad_cube.obj")
    assert (len(m.vertices), len(m.faces), len(m.edges)) == (8, 12, 12)
    assert _faces_point_outward(m)        # z çevrilince yüzler yine dışa bakar
    assert m.vertices[:, 2].min() == -1   # vt/vn/o/s satırları karışmadı


def test_wireframe_only_palette_color():
    p = pal("blood_coal")
    img = Image.new("RGB", (270, 480), p["night"])
    before = np.array(img)
    cam = Camera(eye=(3, 2.5, -5), focal=120, center=(135, 190))
    draw_wireframe(img, p, make_cube(2), rotate_y(0.5), cam, "moon")
    after = np.array(img)
    changed = (after != before).any(axis=2)
    assert changed.sum() > 50                                   # bir şey çizildi
    assert (after[changed] == p["moon"]).all()                 # değişen her piksel tam palet rengi


def test_wireframe_camera_inside_does_not_crash():
    p = pal("blood_coal")
    img = Image.new("RGB", (270, 480), p["night"])
    cam = Camera(eye=(0, 0, 0), target=(0, 0, 1))   # kamera küpün tam ortasında
    draw_wireframe(img, p, make_cube(2), np.eye(3), cam, "moon")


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
