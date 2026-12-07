"""render3d rasterizer: dolu üçgenleri tuvale piksel piksel boyar.

Yöntem (barycentric / kenar fonksiyonu): üçgenin kutusundaki her pikselin ORTASINA
"üç kenarın da iç tarafında mısın?" diye sorulur. Evetse piksel üçgenin içindedir.
Aynı hesap, pikselin üç köşeye ne kadar yakın olduğunu da (ağırlık) verir; derinlik
bu ağırlıklarla köşelerden karıştırılır.

Kurallar:
- z-buffer: her piksel o ana kadarki en yakın derinliği tutar; daha uzak üçgen yazamaz.
- Arka yüz eleme: yüzün dışa bakan oku kameraya bakmıyorsa üçgen çizilmez.
- Near kuralı: köşelerinden biri near'dan yakında/arkada olan üçgen tamamen atlanır
  (kırpma yok, bilinen sınırlama; docs/RENDER3D.md).
- Üst-sol kuralı: iki üçgenin ortak kenarına tam denk gelen piksel sadece birine verilir.

    rt = RenderTarget()
    draw_mesh(rt, p, make_cube(2), rotate_y(0.5), cam, "main2")
    rt.composite(img)
"""
import hashlib

import numpy as np
from PIL import Image

from engine.pixelkit import BAYER4
from .math3d import compose, transform_points

W, H = 270, 480


class RenderTarget:
    """Çizimin üç tamponu (hepsi H x W):
    color     (H,W,3) uint8, palet rengi
    depth     (H,W)   float, kameraya uzaklık (z); inf = boş
    object_id (H,W)   int32, pikseli hangi obje boyadı; -1 = boş (ileride kontur için)"""

    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.clear()

    def clear(self):
        self.color = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        self.depth = np.full((self.h, self.w), np.inf)
        self.object_id = np.full((self.h, self.w), -1, dtype=np.int32)

    @property
    def filled(self):
        """Boyanmış pikseller (True/False)."""
        return np.isfinite(self.depth)

    def composite(self, img):
        """Boyanmış pikselleri PIL görselinin üstüne koyar; boşlar arka planda kalır."""
        arr = np.array(img.convert("RGB"))
        mask = self.filled
        arr[mask] = self.color[mask]
        img.paste(Image.fromarray(arr, "RGB"))
        return img

    def digest(self):
        """Üç tamponun SHA-256 özeti: aynı girdi → aynı özet (determinizm testi)."""
        h = hashlib.sha256()
        for a in (self.color, self.depth, self.object_id):
            h.update(np.ascontiguousarray(a).tobytes())
        return h.hexdigest()[:16]


# ---------------------------------------------------------------- tek üçgen
def _edge(ax, ay, bx, by, px, py):
    """Kenar fonksiyonu: p, a→b kenarının hangi tarafında? (>0 bir taraf, <0 öbür, 0 tam üstünde)
    Değeri aynı zamanda a, b, p üçgeninin alanının 2 katı."""
    return (bx - ax) * (py - ay) - (by - ay) * (px - ax)


def _is_top_left(ax, ay, bx, by):
    """Üst-sol kuralı (ekranda y aşağı, alan pozitif sırada):
    üst kenar = yatay ve sağa giden, sol kenar = yukarı giden."""
    dy, dx = by - ay, bx - ax
    return (dy == 0 and dx > 0) or dy < 0


def draw_triangle(rt, xy, z, color, object_id=0, ortho=False, color2=None, t=0.0):
    """Ekrandaki üçgeni (xy: 3x2 tamsayı piksel, z: 3 kamera derinliği) tampona boyar.
    ortho=False iken derinlik 1/z üzerinden karıştırılır (perspektifte doğru olan bu).
    color2 verilirse üçgen color ile color2 arasında Bayer 4x4 dither'la dolar:
    piksel color2 olur eğer t > BAYER4[y % 4, x % 4] (pixelkit.dither_gradient ile aynı kural)."""
    (ax, ay), (bx, by), (cx, cy) = np.asarray(xy, dtype=float)
    za, zb, zc = (float(v) for v in z)
    area = _edge(ax, ay, bx, by, cx, cy)
    if area == 0:
        return                                    # çizgiye dönmüş üçgen: boyanacak alan yok
    if area < 0:                                  # sırayı hep aynı yöne çevir
        bx, by, cx, cy, zb, zc = cx, cy, bx, by, zc, zb
        area = -area

    # üçgenin ekrandaki kutusu, tuvale kırpılmış
    x0 = max(int(np.floor(min(ax, bx, cx))), 0)
    x1 = min(int(np.ceil(max(ax, bx, cx))), rt.w - 1)
    y0 = max(int(np.floor(min(ay, by, cy))), 0)
    y1 = min(int(np.ceil(max(ay, by, cy))), rt.h - 1)
    if x0 > x1 or y0 > y1:
        return                                    # tamamen ekran dışı

    # kutudaki her pikselin ortası
    px, py = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    w0 = _edge(bx, by, cx, cy, px, py)            # a köşesinin ağırlığı (karşı kenar b→c)
    w1 = _edge(cx, cy, ax, ay, px, py)            # b köşesinin ağırlığı
    w2 = _edge(ax, ay, bx, by, px, py)            # c köşesinin ağırlığı

    inside = np.ones_like(w0, dtype=bool)
    for w, edge in ((w0, (bx, by, cx, cy)), (w1, (cx, cy, ax, ay)), (w2, (ax, ay, bx, by))):
        inside &= (w > 0) | ((w == 0) & _is_top_left(*edge))
    if not inside.any():
        return

    l0, l1, l2 = w0 / area, w1 / area, w2 / area  # 0..1, toplamları 1
    if ortho:
        depth = l0 * za + l1 * zb + l2 * zc
    else:
        depth = 1.0 / (l0 / za + l1 / zb + l2 / zc)

    region = (slice(y0, y1 + 1), slice(x0, x1 + 1))
    win = inside & (depth < rt.depth[region])     # z-buffer: sadece daha yakınsa yaz
    rt.depth[region][win] = depth[win]
    if color2 is None:
        rt.color[region][win] = color
    else:
        ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]           # ekran koordinatı: desen ekrana sabit
        use2 = t > BAYER4[ys % 4, xs % 4]
        rt.color[region][win & ~use2] = color
        rt.color[region][win & use2] = color2
    rt.object_id[region][win] = object_id


# ---------------------------------------------------------------- bütün mesh
def front_facing(cam_pts, faces, ortho=False):
    """Hangi üçgen kameraya dönük? (M,) bool.
    n = cross(b-a, c-a) yüzün dışa bakan oku. Perspektifte kamera (0,0,0)'da: dot(n, a) < 0
    ise ok kameraya doğru. Ortografikte bakış yönü +z: n.z < 0 ise kameraya doğru."""
    a, b, c = cam_pts[faces[:, 0]], cam_pts[faces[:, 1]], cam_pts[faces[:, 2]]
    n = np.cross(b - a, c - a)
    if ortho:
        return n[:, 2] < 0
    return np.einsum("ij,ij->i", n, a) < 0


def prepare_mesh(mesh, model, camera, cull=True):
    """Çizimden önceki ortak hazırlık: kamera uzayı, ekran pikselleri, derinlik ve
    çizilecek üçgenlerin numaraları (arka yüz ve near kuralı uygulanmış)."""
    cam_pts = transform_points(compose(camera.view(), model), mesh.vertices)
    xy, _ = camera.project(cam_pts)
    z = cam_pts[:, 2]
    faces = mesh.faces
    keep = np.ones(len(faces), dtype=bool)
    if cull:
        keep &= front_facing(cam_pts, faces, camera.ortho)
    keep &= (z[faces] > camera.near).all(axis=1)          # near kuralı: tek köşe bile arkadaysa atla
    return xy, z, np.flatnonzero(keep)


def draw_mesh(rt, p, mesh, model, camera, roles="light", object_id=0, cull=True):
    """Mesh'i dolu, düz renkli üçgenlerle çizer (ışık yok; ışıklı çizim: shading.py).
    roles: tek palet rolü ("main2") ya da her üçgene bir rol listesi
           (yüz başına renk için mesh.roles_per_polygon([...]))."""
    xy, z, idx = prepare_mesh(mesh, model, camera, cull)
    per_face = [roles] * len(mesh.faces) if isinstance(roles, str) else list(roles)
    for i in idx:
        f = mesh.faces[i]
        draw_triangle(rt, xy[f], z[f], p[per_face[i]], object_id, camera.ortho)
