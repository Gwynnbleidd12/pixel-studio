"""render3d gölgelendirme: yüz başına ışık (flat shading) → palet rampası → Bayer dither.

Akış, her üçgen için:
1) normal: yüzün dışa bakan oku (1 uzunlukta), dünya uzayında
2) ışık: d = dot(normal, to_light) → -1 (ışığa sırtı dönük) .. 1 (ışığa tam bakıyor)
   value = (d + wrap) / (1 + wrap), 0-1 arasına kırpılır
3) rampa: value rampadaki iki komşu rengin arasına düşer; aradaki pay t
4) dither: piksel üstteki renk olur eğer t > BAYER4[y % 4, x % 4] (dither_gradient kuralı)
Sonuç: her piksel rampadaki rollerden biri, palet dışı renk üretilemez.

    draw_shaded_mesh(rt, p, make_cube(2), rotate_y(0.6), cam, RAMPS["blood"])
"""
import numpy as np

from .math3d import normalize, transform_points
from .raster import draw_triangle, prepare_mesh

# Rampalar: koyudan parlağa, sadece palet rolleri. blood ve stone onaylı (2026-12-07), chrome geçici.
RAMPS = {
    "blood": ["bg0", "main_dk", "main", "main2"],            # bordo obje: pelerin, tabut, kan (glow yok: main2→glow geçişi pembe gürültü yapıyordu)
    "stone": ["bg0", "bg2", "mid", "brown", "light"],        # taş / şato / ahşap
    "chrome": ["bg0", "night", "moon", "light", "glow"],     # gece / krom / Y2K küp (GEÇİCİ: light/glow sıcak, soğuk beyaz yok)
}

DEFAULT_LIGHT = normalize([-0.5, 0.8, -0.6])  # sol üst önden gelen ışık (yüzeyden ışığa doğru)


def face_normals(points, faces):
    """Her üçgenin dışa bakan, 1 uzunluktaki oku. (M,3)"""
    a, b, c = points[faces[:, 0]], points[faces[:, 1]], points[faces[:, 2]]
    n = np.cross(b - a, c - a)
    length = np.linalg.norm(n, axis=1, keepdims=True)
    return n / np.where(length > 0, length, 1.0)


def light_values(normals, to_light=DEFAULT_LIGHT, wrap=1.0):
    """Yüz başına 0-1 ışık değeri.
    wrap=0: klasik Lambert, ışığı görmeyen bütün yüzler aynı koyulukta (0).
    wrap=1: yarım Lambert, ışığa sırtı dönük yüzler de kademeli koyulaşır; en koyusu tam ters bakan."""
    d = normals @ normalize(to_light)
    return np.clip((d + wrap) / (1.0 + wrap), 0.0, 1.0)


def ramp_pick(value, ramp):
    """0-1 değeri rampada iki komşu role ve aradaki paya çevirir: (alt_rol, üst_rol, t).
    value=0 → (ramp[0], ramp[1], 0)  saf en koyu; value=1 → (ramp[-2], ramp[-1], 1) saf en parlak."""
    s = float(value) * (len(ramp) - 1)
    lo = min(int(np.floor(s)), len(ramp) - 2)
    return ramp[lo], ramp[lo + 1], s - lo


def draw_shaded_mesh(rt, p, mesh, model, camera, ramp, to_light=DEFAULT_LIGHT, wrap=1.0,
                     object_id=0, cull=True):
    """Mesh'i ışıklı çizer: her üçgen ışık değerine göre rampanın iki rengi arasında dither'lanır."""
    world = transform_points(model, mesh.vertices)
    values = light_values(face_normals(world, mesh.faces), to_light, wrap)
    xy, z, idx = prepare_mesh(mesh, model, camera, cull)
    for i in idx:
        f = mesh.faces[i]
        lo, hi, t = ramp_pick(values[i], ramp)
        draw_triangle(rt, xy[f], z[f], p[lo], object_id, camera.ortho, color2=p[hi], t=t)
