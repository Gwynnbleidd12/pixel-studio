"""render3d kamera: nerede duruyor, nereye bakıyor, nasıl çiziyor, titremesin diye nasıl hizalanıyor.

    cam = Camera(eye=(0, 0, -6), focal=140, center=(128, 190))            # perspektif
    iso = Camera.isometric(scale=18, center=(128, 200))                    # 2:1 pixel izometri
    iso.snap = True                                                        # kayarken kenarlar titremesin

Pixel snapping (snap=True):
Kamera yarım piksel kayınca her köşe kendi başına yuvarlanır: kimi köşe bir sonraki piksele
atlar, kimisi atlamaz, kenarların merdiveni karede "kaynar". Çözüm: dünyada sabit bir çapa
noktası (snap_anchor, varsayılan dünya merkezi) seçilir; ekrandaki konumunun kesirli kısmı
hesaplanır ve BÜTÜN noktalardan çıkarılır. Çapa her karede tam piksele oturur, sahne de
onunla birlikte tam piksel adımlarla kayar. Ortografikte bu kesindir: kare, bir önceki karenin
birebir kaydırılmış hali olur. Perspektifte sadece çapanın derinliğindeki noktalar kesin oturur;
yakındaki ve uzaktaki noktalar farklı hızda kaydığı için (paralaks) onlarda az titreme kalabilir.
"""
import numpy as np

from .math3d import NEAR, look_at, project_orthographic, project_perspective, to_pixels, transform_points

MODES = ("perspective", "orthographic")


class Camera:
    """eye: kameranın yeri, target: baktığı nokta, up: ekranın yukarısı.
    mode "perspective": uzaktaki küçük (focal kullanılır, piksel/birim derinlik 1'de)
    mode "orthographic": mesafe boyutu değiştirmez (scale: 1 dünya birimi kaç piksel)
    center: dünyadaki target'ın ekrandaki yeri. snap: pixel snapping (yukarıya bak)."""

    def __init__(self, eye, target=(0, 0, 0), up=(0, 1, 0), mode="perspective", focal=120,
                 scale=20, center=(135, 240), near=NEAR, snap=False, snap_anchor=(0, 0, 0)):
        if mode not in MODES:
            raise ValueError(f"mode {MODES} olmalı, gelen: {mode!r}")
        self.eye = np.asarray(eye, dtype=float)
        self.target = np.asarray(target, dtype=float)
        self.up = up
        self.mode, self.focal, self.scale = mode, focal, scale
        self.center, self.near = center, near
        self.snap, self.snap_anchor = snap, np.asarray(snap_anchor, dtype=float)

    @property
    def ortho(self):
        return self.mode == "orthographic"

    @classmethod
    def isometric(cls, target=(0, 0, 0), scale=16, center=(135, 240), elevation=30.0,
                  azimuth=45.0, distance=50.0, **kw):
        """Pixel art izometrisi: ortografik, 45° yandan, varsayılan 30° yukarıdan.
        30°'de yerdeki kenarlar ekranda 2 piksel yana 1 piksel aşağı gider (2:1), merdiven temiz olur.
        (Matematiksel izometri 35,26°'dir; orada eğim 1:1,73 olur ve merdiven düzensizleşir.)"""
        el, az = np.radians(elevation), np.radians(azimuth)
        offset = np.array([np.sin(az) * np.cos(el), np.sin(el), -np.cos(az) * np.cos(el)])
        target = np.asarray(target, dtype=float)
        return cls(target + distance * offset, target, mode="orthographic", scale=scale,
                   center=center, **kw)

    def move(self, delta):
        """Kamerayı (eye ve target birlikte) delta kadar kaydırır, bakış yönü aynı kalır."""
        self.eye = self.eye + delta
        self.target = self.target + delta

    def view(self):
        """Dünya → kamera uzayı matrisi."""
        return look_at(self.eye, self.target, self.up)

    def _project_f(self, cam_points):
        if self.ortho:
            return project_orthographic(cam_points, self.scale, self.center, self.near, round_px=False)
        return project_perspective(cam_points, self.focal, self.center, self.near, round_px=False)

    def snap_offset(self):
        """Çapanın ekrandaki kesirli kayması: çapayı tam piksele oturtmak için eklenecek (dx, dy).
        Snapping kapalıysa (0, 0)."""
        if not self.snap:
            return np.zeros(2)
        anchor = transform_points(self.view(), self.snap_anchor)
        xy, ok = self._project_f(anchor)
        if not ok[0]:
            return np.zeros(2)                       # çapa kameranın arkasında: hizalama yapma
        return np.floor(xy[0] + 0.5) - xy[0]

    def project(self, cam_points):
        """Kamera uzayındaki noktaları tam piksele çevirir: (xy int (N,2), visible (N,))."""
        xy, ok = self._project_f(cam_points)
        xy = xy + self.snap_offset()
        return to_pixels(xy[:, 0], xy[:, 1]), ok
