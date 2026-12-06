"""hit_impact_ring: ete vuruşun darbe halkası (video 004, zombiye vuruş).

Vuruş noktasında 4 kare. Hedefi örtmez: dolu bulut yok, yalnızca ince halka ve dışa
fırlayan birkaç parçacık; içi boş kalır, donma anında hedef ve kılıcın değdiği nokta net
görünür. Flaş yalnızca 0. karede, küçük ve dither'lı. Yalnızca palet rolleri.

  0: küçük light flaş noktası (merkez light, çevresi dither'lı glow; yarıçap 2)
  1: ince halka (light), r 4; 4 parçacık (moon) halkanın dışında
  2: halka r 7, kesikli; parçacıklar uzaklaşır
  3: halkadan birkaç nokta kalır; parçacıklar en uzakta, tek piksel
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
RING_R = (None, 4.0, 7.0, 9.5)
# parçacıklar: yön (derece) ve karelere göre uzaklık; çaprazlar ve yanlar karışık
_PARTICLES = [(-150, 1.0), (-35, 1.15), (25, 0.9), (150, 1.1), (95, 0.95)]
_PDIST = (None, 6.0, 9.0, 11.5)


def _frame(p, k):
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    rr = np.hypot(xx - C, yy - C)
    ang = np.arctan2(yy - C, xx - C)
    bay = BAYER4[yy % 4, xx % 4]
    out = np.zeros((SIZE, SIZE, 4), np.uint8)

    def paint(m, role):
        out[m, :3] = p[role]
        out[m, 3] = 255

    if k == 0:                                           # küçük, dither'lı flaş noktası
        paint((rr <= 2.2) & (bay < 0.5), "glow")
        paint(rr <= 1.0, "light")
        return Image.fromarray(out, "RGBA")
    ring = np.abs(rr - RING_R[k]) < 0.6                  # ince (1 px) halka
    if k == 2:
        ring &= np.floor((ang + math.pi) / (math.pi / 6)) % 2 == 0          # kesikli
    if k == 3:
        ring &= (np.floor((ang + math.pi) / (math.pi / 4)) % 2 == 0) & (bay < 0.4)
    paint(ring, "light" if k < 3 else "moon")
    px = out
    for deg, s in _PARTICLES:                            # parçacıklar: 2 px çizgi, sonra nokta
        a = math.radians(deg)
        d = _PDIST[k] * s
        x, y = round(C + math.cos(a) * d), round(C + math.sin(a) * d)
        if 0 <= x < SIZE and 0 <= y < SIZE:
            px[y, x, :3] = p["moon" if k < 3 else "light"]; px[y, x, 3] = 255
        if k < 3:
            x2, y2 = round(C + math.cos(a) * (d - 1.2)), round(C + math.sin(a) * (d - 1.2))
            if 0 <= x2 < SIZE and 0 <= y2 < SIZE:
                px[y2, x2, :3] = p["light"]; px[y2, x2, 3] = 255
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
