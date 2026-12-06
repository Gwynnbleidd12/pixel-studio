"""hit_impact_ring: ete vuruşun darbe halkası (video 004, ghoul'a vuruş).

Vuruş noktasında 4 kare: genişleyen ince halka + kısa, koyu darbe bulutu + dither'lı flaş.
Kan yok: et üstüne vuruşun 'tok'luğunu şekille anlatır. Yalnızca palet rolleri, ara renk
ya da saydamlık yok (dither ile yoğunluk).

  0: çarpma. Küçük halka (light), merkezde dither'lı flaş (glow/light), bulut tomurcuğu
  1: halka büyür (light dış, moon iç), bulut kabarır (mid gövde, bg2 gölge, kenarda light)
  2: halka kopuk kopuk (kesikli), bulut en büyük, flaş yok
  3: halkadan birkaç nokta, bulut dither ile dağılır
Tuval 25x25, merkez (12, 12).

    draw_impact_ring(img, p, cx, cy, age)        # age 0-3
"""
from functools import lru_cache
import math
import numpy as np
from PIL import Image
from ..pixelkit import BAYER4

SIZE, C = 25, 12
FRAMES = 4
RING_R = (3.5, 6.5, 9.5, 11.0)                       # halka yarıçapı
# bulut: (dx, dy, yarıçap) puf'ları; kare başına ölçek ve dağılma
_PUFFS = [(-3, 1, 3.0), (2, 2, 2.6), (0, -2, 2.4), (4, -1, 2.0), (-1, 4, 2.2)]
CLOUD = ((0.45, 0.0), (0.85, 0.0), (1.1, 0.0), (1.2, 0.5))    # (ölçek, dither ile silinme)


def _frame(p, k):
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    rr = np.hypot(xx - C, yy - C)
    ang = np.arctan2(yy - C, xx - C)
    bay = BAYER4[yy % 4, xx % 4]
    out = np.zeros((SIZE, SIZE, 4), np.uint8)

    def paint(m, role):
        out[m, :3] = p[role]
        out[m, 3] = 255

    # bulut: puf maskeleri; ışık sol üstten (kenarda light), alt sağda bg2 gölge
    sc, fade = CLOUD[k]
    cloud = np.zeros((SIZE, SIZE), bool)
    lit = np.zeros((SIZE, SIZE), bool)
    for dx, dy, r in _PUFFS:
        d = np.hypot(xx - (C + dx * sc), yy - (C + dy * sc))
        cloud |= d <= r * sc
        lit |= np.hypot(xx - (C + dx * sc) + 1, yy - (C + dy * sc) + 1) <= r * sc - 0.5
    keep = bay >= fade
    body = cloud & keep
    paint(body, "bg2")
    paint(body & ~np.roll(np.roll(cloud, -1, 0), -1, 1), "bg2")
    paint(body & np.roll(np.roll(cloud, 1, 0), 1, 1), "mid")
    rim = body & (~np.roll(cloud, 1, 0) | ~np.roll(cloud, 1, 1))   # üst ve sol kenar
    paint(rim, "light")
    # halka
    R = RING_R[k]
    ring = np.abs(rr - R) < 0.75
    if k == 2:
        ring &= (np.floor((ang + math.pi) / (math.pi / 6)) % 2 == 0)   # kesikli
    if k == 3:
        ring &= (np.floor((ang + math.pi) / (math.pi / 4)) % 2 == 0) & (bay < 0.35)
    paint(ring, "light")
    if k == 1:
        paint((np.abs(rr - (R - 1)) < 0.5) & (bay < 0.5), "moon")
    # dither'lı flaş (yalnızca ilk iki kare)
    if k < 2:
        fr = 4.5 if k == 0 else 3.0
        thr = 0.7 if k == 0 else 0.35
        paint((rr < fr) & (bay < thr * (1 - rr / fr)), "glow")
        if k == 0:
            paint(rr < 1.2, "light")
    return Image.fromarray(out, "RGBA")


@lru_cache(maxsize=None)
def _cached(p_items):
    p = dict(p_items)
    return [_frame(p, k) for k in range(FRAMES)]


def impact_ring_frames(p):
    return _cached(tuple(sorted(p.items())))


def draw_impact_ring(img, p, cx, cy, age):
    """age: vuruştan beri kare (0-3 çizilir). Döndürür: çizildi mi."""
    if not 0 <= age < FRAMES:
        return False
    f = impact_ring_frames(p)[age]
    img.paste(f, (cx - C, cy - C), f)
    return True
