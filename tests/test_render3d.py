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
    look_at, project_perspective, project_orthographic,
)
from engine.render3d.camera import Camera  # noqa: E402
from engine.render3d.outline import apply_outline, outline_mask  # noqa: E402
from engine.render3d.mesh import (  # noqa: E402
    Mesh, make_cube, make_pyramid, make_plane, load_obj, draw_wireframe,
)
from engine.render3d.raster import RenderTarget, draw_triangle, draw_mesh  # noqa: E402
from engine.render3d.shading import (  # noqa: E402
    RAMPS, draw_shaded_mesh, ramp_pick, ramp_nearest, light_values,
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


# ---------------------------------------------------------------- aşama 3: rasterizer
RED, BLUE = (177, 58, 63), (18, 26, 43)
CAM0 = dict(eye=(0, 0, 0), target=(0, 0, 1), focal=100, center=(135, 240))


def _overlap(order):
    rt = RenderTarget()
    front = ([[100, 200], [180, 200], [140, 280]], [5, 5, 5], RED, 1)
    back = ([[110, 190], [190, 230], [120, 290]], [10, 10, 10], BLUE, 2)
    for xy, z, col, oid in (front, back) if order == 0 else (back, front):
        draw_triangle(rt, xy, z, col, oid)
    return rt


def test_front_triangle_covers_back_any_order():
    a, b = _overlap(0), _overlap(1)
    assert a.digest() == b.digest()                       # çizim sırası sonucu değiştirmez
    assert tuple(a.color[230, 140]) == RED and a.object_id[230, 140] == 1


def test_backface_is_not_drawn():
    tri = [[-1, -1, 5], [1, -1, 5], [0, 1, 5]]           # dışa bakan ok +z: kameradan uzağa
    p = {"x": RED}
    away = RenderTarget()
    draw_mesh(away, p, Mesh(tri, [[0, 1, 2]]), np.eye(3), Camera(**CAM0), "x")
    toward = RenderTarget()
    draw_mesh(toward, p, Mesh(tri, [[0, 2, 1]]), np.eye(3), Camera(**CAM0), "x")
    assert away.filled.sum() == 0 and toward.filled.sum() > 0


def test_shared_edge_no_gap_no_overlap():
    # 10x10'luk kare iki üçgenden: her piksel tam bir üçgene ait olmalı
    t1, t2 = RenderTarget(), RenderTarget()
    draw_triangle(t1, [[10, 10], [20, 10], [20, 20]], [5, 5, 5], RED)
    draw_triangle(t2, [[10, 10], [20, 20], [10, 20]], [5, 5, 5], RED)
    assert (t1.filled & t2.filled).sum() == 0
    assert (t1.filled | t2.filled).sum() == 100


def test_triangle_behind_camera_is_skipped():
    rt = RenderTarget()
    tri = Mesh([[-1, -1, 5], [0, 1, -1], [1, -1, 5]], [[0, 1, 2]])
    draw_mesh(rt, {"x": RED}, tri, np.eye(3), Camera(**CAM0), "x", cull=False)
    assert rt.filled.sum() == 0


def _solid_cube():
    p = pal("blood_coal")
    cube = make_cube(2)
    roles = cube.roles_per_polygon(["main2", "main", "main_dk", "moon", "brown", "light"])
    rt = RenderTarget()
    cam = Camera(eye=(0, 0, -6), focal=140, center=(128, 190))
    draw_mesh(rt, p, cube, compose(rotate_x(0.45), rotate_y(0.6)), cam, roles)
    return rt, p


def test_render_is_deterministic():
    assert _solid_cube()[0].digest() == _solid_cube()[0].digest()


def test_solid_only_palette_colors_and_three_faces():
    rt, p = _solid_cube()
    img = rt.composite(Image.new("RGB", (270, 480), p["night"]))
    used = {tuple(c) for c in np.array(img).reshape(-1, 3)}
    assert used <= set(p.values())
    # küpün aynı anda en fazla 3 yüzü görünür
    faces_seen = {tuple(c) for c in rt.color[rt.filled]}
    assert len(faces_seen) == 3



# ---------------------------------------------------------------- aşama 4: gölgelendirme
def _lit_triangle(ramp, to_light):
    """Kameraya (−z) bakan tek üçgen, verilen ışıkla."""
    p = pal("blood_coal")
    rt = RenderTarget()
    tri = Mesh([[-1, -1, 5], [0, 1, 5], [1, -1, 5]], [[0, 1, 2]])   # dışa bakan ok −z
    draw_shaded_mesh(rt, p, tri, np.eye(3), Camera(**CAM0), ramp, to_light=to_light)
    return rt, p


def test_light_facing_face_is_brightest_back_is_darkest():
    for ramp in RAMPS.values():
        rt, p = _lit_triangle(ramp, (0, 0, -1))      # ışık tam karşıdan
        assert rt.filled.sum() > 0
        assert (rt.color[rt.filled] == p[ramp[-1]]).all()
        rt, p = _lit_triangle(ramp, (0, 0, 1))       # ışık tam arkadan
        assert (rt.color[rt.filled] == p[ramp[0]]).all()


def test_ramp_pick_ends_and_middle():
    r = ["a", "b", "c", "d", "e"]
    assert ramp_pick(0.0, r) == ("a", "b", 0.0)
    assert ramp_pick(1.0, r) == ("d", "e", 1.0)
    lo, hi, t = ramp_pick(0.6, r)                     # 0.6 * 4 = 2.4 → c ile d arası, pay 0.4
    assert (lo, hi) == ("c", "d") and abs(t - 0.4) < 1e-9


def test_light_values_range():
    n = np.array([[0, 0, -1], [0, 0, 1], [1, 0, 0]], dtype=float)
    v = light_values(n, (0, 0, -1), wrap=1.0)
    assert np.allclose(v, [1.0, 0.0, 0.5])
    v0 = light_values(n, (0, 0, -1), wrap=0.0)       # klasik Lambert: yan yüz de 0
    assert np.allclose(v0, [1.0, 0.0, 0.0])


def test_shaded_only_palette_colors():
    p = pal("blood_coal")
    cam = Camera(eye=(0, 0, -6), focal=140, center=(128, 190))
    for ramp in RAMPS.values():
        rt = RenderTarget()
        draw_shaded_mesh(rt, p, make_cube(2), compose(rotate_x(-0.5), rotate_y(0.7)), cam, ramp)
        img = rt.composite(Image.new("RGB", (270, 480), p["bg1"]))
        used = {tuple(c) for c in np.array(img).reshape(-1, 3)}
        assert used <= {p[r] for r in ramp} | {p["bg1"]}



# ---------------------------------------------------------------- face_dither seçeneği
def _lit_at(value, face_dither):
    """Kameraya bakan üçgen, ışık değeri tam 'value' olacak şekilde (wrap=1: d = 2*value - 1)."""
    d = 2 * value - 1
    to_light = (np.sqrt(1 - d * d), 0, -d)            # normal (0,0,-1) ile dot = d
    p = pal("blood_coal")
    rt = RenderTarget()
    tri = Mesh([[-1, -1, 5], [0, 1, 5], [1, -1, 5]], [[0, 1, 2]])
    draw_shaded_mesh(rt, p, tri, np.eye(3), Camera(**CAM0), RAMPS["stone"],
                     to_light=to_light, face_dither=face_dither)
    return {tuple(c) for c in rt.color[rt.filled]}, p


def test_ramp_nearest():
    r = ["a", "b", "c", "d", "e"]
    assert [ramp_nearest(v, r) for v in (0, 0.6, 0.65, 1)] == ["a", "c", "d", "e"]


def test_face_dither_off_gives_one_flat_color():
    cols, p = _lit_at(0.6, face_dither=False)          # stone: 0.6*4 = 2.4 → 2. basamak (mid)
    assert cols == {p["mid"]}


def test_face_dither_on_keeps_two_color_mix():
    cols, p = _lit_at(0.6, face_dither=True)           # mid ile brown arası, pay 0.4
    assert cols == {p["mid"], p["brown"]}



# ---------------------------------------------------------------- aşama 5: kontur ve kamera
def _neighbors_same(rt):
    """İç pikseller: kendisi ve 4 komşusu boyanmış, hepsi aynı objeden."""
    oid, f = rt.object_id, rt.filled
    inner = np.zeros_like(f)
    c = oid[1:-1, 1:-1]
    inner[1:-1, 1:-1] = (f[1:-1, 1:-1] & (oid[:-2, 1:-1] == c) & (oid[2:, 1:-1] == c)
                         & (oid[1:-1, :-2] == c) & (oid[1:-1, 2:] == c))
    return inner


def _outlined_cube(enabled=True):
    p = pal("blood_coal")
    rt = RenderTarget()
    cam = Camera(eye=(0, 0, -6), focal=140, center=(128, 190))
    draw_shaded_mesh(rt, p, make_cube(2), compose(rotate_x(-0.5), rotate_y(0.7)), cam,
                     RAMPS["stone"], object_id=1)
    before = rt.color.copy()
    mask = apply_outline(rt, p, enabled=enabled)
    return rt, before, mask, p


def test_outline_only_on_edges():
    rt, before, mask, p = _outlined_cube()
    changed = (rt.color != before).any(axis=2)
    assert mask.sum() > 0
    assert (rt.color[mask] == p["bg0"]).all()               # sadece bg0 basıldı
    assert not (changed & ~mask).any()                      # maske dışında hiçbir piksel değişmedi
    assert not (mask & _neighbors_same(rt)).any()           # yüz içlerine dokunulmadı
    f = rt.filled                                            # boşlukla komşu her obje pikseli kenardır
    silhouette = f & ~_neighbors_same(rt)
    assert (mask == silhouette).all()                       # tek obje, dışbükey: kontur = siluet, 1 px


def test_outline_off_changes_nothing():
    rt, before, mask, _ = _outlined_cube(enabled=False)
    assert mask.sum() == 0 and (rt.color == before).all()


def test_outline_goes_on_front_object():
    p = {"a": RED, "b": BLUE, "bg0": (11, 8, 9)}
    rt = RenderTarget()
    draw_triangle(rt, [[100, 200], [180, 200], [140, 280]], [5, 5, 5], RED, object_id=1)    # önde
    draw_triangle(rt, [[60, 150], [220, 150], [140, 320]], [10, 10, 10], BLUE, object_id=2)  # arkada
    mask = outline_mask(rt)
    # iki objenin değdiği yerde çizgi öndeki (1) objenin pikselinde
    touching = np.zeros_like(mask)
    oid = rt.object_id
    touching[:, :-1] |= (oid[:, :-1] == 1) & (oid[:, 1:] == 2)
    touching[:, 1:] |= (oid[:, 1:] == 1) & (oid[:, :-1] == 2)
    assert (mask[touching]).all()
    assert not (mask & (oid == 2) & (np.roll(oid, 1, 1) == 1)).any()   # arkadakinin pikseli boyanmadı


def _iso_frames(snap, n=10, step_px=0.3):
    """İzometrik kamera her karede ekranda step_px piksel sağa kayar. Kareleri döndürür."""
    p = pal("blood_coal")
    cam = Camera.isometric(scale=16, center=(135, 240), snap=snap)
    right = cam.view()[0, :3]                                  # kameranın sağ ekseni (dünyada)
    frames = []
    for k in range(n):
        c = Camera.isometric(scale=16, center=(135, 240), snap=snap)
        c.move(right * step_px * k / c.scale)
        rt = RenderTarget()
        draw_shaded_mesh(rt, p, make_cube(2), compose(rotate_y(0.3)), c, RAMPS["blood"], object_id=1)
        frames.append(rt)
    return frames


def _integer_shift(a, b, max_shift=6):
    """b, a'nın tam piksel yatay kaydırılmış hali mi? Evetse kayma miktarı, değilse None."""
    for dx in range(-max_shift, max_shift + 1):
        if (np.roll(a.object_id, dx, axis=1) == b.object_id).all() and            (np.roll(a.color, dx, axis=1) == b.color).all():
            return dx
    return None


def test_snapping_moves_in_whole_pixels():
    frames = _iso_frames(snap=True)
    shifts = [_integer_shift(frames[0], f) for f in frames]
    assert None not in shifts                                  # her kare, ilkinin tam kaydırması
    steps = np.diff(shifts)
    assert set(steps.tolist()) <= {0, -1}                      # 0.3 px adımda: ya yerinde ya 1 px
    assert shifts[-1] == -3                                    # 9 * 0.3 = 2.7 px → 3 px (sahne sola)


def test_without_snapping_shape_wobbles():
    frames = _iso_frames(snap=False)
    assert any(_integer_shift(frames[0], f) is None for f in frames)


def test_isometric_is_2_to_1():
    cam = Camera.isometric(scale=16, center=(0, 0))
    pts = transform_points(cam.view(), [[0, 0, 0], [1, 0, 0]])
    xy, _ = cam.project(pts)
    dx, dy = xy[1] - xy[0]
    assert abs(abs(dx) - 2 * abs(dy)) <= 1                     # yerdeki x kenarı: 2 yana, 1 aşağı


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
