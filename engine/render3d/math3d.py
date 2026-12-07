"""render3d matematiği: döndürme, kamera (look_at) ve projeksiyon.

Koordinat kuralı (bütün render3d bunu kullanır):
- Dünya ve kamera uzayı: x sağa, y yukarı, z ileri (kameranın baktığı yön).
- Kameranın önündeki noktanın z'si pozitiftir; z <= near olan nokta görünmez.
- Ekran: piksel tamsayı, (0, 0) sol üst, y AŞAĞI doğru artar.

Matrisler noktayı soldan çarpar: p' = M @ p. compose(A, B) önce B'yi, sonra A'yı uygular.

    view = look_at(eye=(0, 2, -6), target=(0, 0, 0))
    cam = transform_points(view, cube)
    xy, ok = project_perspective(cam, focal=120, center=(135, 200))
"""
import numpy as np

NEAR = 0.1      # kameraya bundan yakın (ya da arkasındaki) nokta çizilmez
_EPS = 1e-9     # "sıfır" sayılacak uzunluk


# ---------------------------------------------------------------- vektör
def normalize(v):
    """Vektörü 1 uzunluğa getirir. Sıfır vektör sıfır olarak döner (bölme hatası yok)."""
    v = np.asarray(v, dtype=float)
    n = np.linalg.norm(v)
    return v / n if n > _EPS else np.zeros_like(v)


# ---------------------------------------------------------------- döndürme (3x3, radyan)
def rotate_x(a):
    """x ekseni etrafında döndürme: y ve z değişir, x aynı kalır."""
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0],
                     [0, c, -s],
                     [0, s, c]], dtype=float)


def rotate_y(a):
    """y ekseni etrafında döndürme: x ve z değişir, y aynı kalır.
    Pozitif açı, yukarıdan bakınca x'i z'den uzaklaştırır: (1,0,0) 90°'de (0,0,-1) olur."""
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s],
                     [0, 1, 0],
                     [-s, 0, c]], dtype=float)


def rotate_z(a):
    """z ekseni etrafında döndürme: x ve y değişir, z aynı kalır."""
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0],
                     [s, c, 0],
                     [0, 0, 1]], dtype=float)


# ---------------------------------------------------------------- 4x4 yardımcılar
def to_mat4(m3):
    """3x3 döndürmeyi 4x4'e koyar (öteleme sıfır)."""
    m = np.eye(4)
    m[:3, :3] = m3
    return m


def translate(t):
    """Öteleme: noktayı t kadar kaydıran 4x4 matris."""
    m = np.eye(4)
    m[:3, 3] = np.asarray(t, dtype=float)
    return m


def compose(*mats):
    """Matrisleri birleştirir. compose(A, B, C) = A @ B @ C: önce C, en son A uygulanır.
    3x3 olanlar otomatik 4x4'e çevrilir."""
    out = np.eye(4)
    for m in mats:
        m = np.asarray(m, dtype=float)
        out = out @ (to_mat4(m) if m.shape == (3, 3) else m)
    return out


def transform_points(m, points):
    """(N,3) noktalara 3x3 ya da 4x4 matris uygular, (N,3) döner."""
    p = np.atleast_2d(np.asarray(points, dtype=float))
    m = np.asarray(m, dtype=float)
    if m.shape == (3, 3):
        return p @ m.T
    return p @ m[:3, :3].T + m[:3, 3]


# ---------------------------------------------------------------- kamera
def look_at(eye, target, up=(0, 1, 0)):
    """Dünyayı kameraya göre yazan 4x4 matris (view matrisi).
    Sonuçta kamera (0,0,0)'da, target +z yönünde, up ekranın yukarısı olur."""
    eye = np.asarray(eye, dtype=float)
    forward = normalize(np.asarray(target, dtype=float) - eye)
    if not forward.any():
        raise ValueError("look_at: eye ve target aynı nokta")
    right = normalize(np.cross(up, forward))
    if not right.any():  # dümdüz yukarı/aşağı bakıyor: up işe yaramaz, başka eksen seç
        alt = (0, 0, 1) if abs(forward[2]) < 0.9 else (1, 0, 0)
        right = normalize(np.cross(alt, forward))
    true_up = np.cross(forward, right)
    rot = np.array([right, true_up, forward])   # satırlar: kameranın sağ, yukarı, ileri eksenleri
    m = np.eye(4)
    m[:3, :3] = rot
    m[:3, 3] = -rot @ eye                       # önce kamerayı orijine taşı, sonra çevir
    return m


# ---------------------------------------------------------------- projeksiyon
def _to_pixels(sx, sy):
    """Ekran koordinatını tamsayıya yuvarlar. floor(x+0.5): 2.5 → 3, -2.5 → -2 (hep aynı yöne)."""
    return np.stack([np.floor(sx + 0.5), np.floor(sy + 0.5)], axis=1).astype(int)


def project_perspective(points, focal, center, near=NEAR):
    """Kamera uzayındaki (N,3) noktaları ekrana çizer: uzaktaki küçük görünür.
    sx = cx + x*focal/z, sy = cy - y*focal/z (ekranda y aşağı).
    Döner: (xy (N,2) int, visible (N,) bool). Görünmeyen noktaların xy'si (0,0)'dır, kullanma."""
    p = np.atleast_2d(np.asarray(points, dtype=float))
    z = p[:, 2]
    visible = z > near
    z_safe = np.where(visible, z, 1.0)          # görünmeyende bölme yapılmasın
    cx, cy = center
    sx = np.where(visible, cx + p[:, 0] * focal / z_safe, 0.0)
    sy = np.where(visible, cy - p[:, 1] * focal / z_safe, 0.0)
    return _to_pixels(sx, sy), visible


def project_orthographic(points, scale, center, near=None):
    """Kamera uzayındaki (N,3) noktaları mesafeyle küçültmeden çizer (2.5D / izometrik).
    sx = cx + x*scale, sy = cy - y*scale. near verilirse z <= near olanlar görünmez sayılır.
    Döner: (xy (N,2) int, visible (N,) bool)."""
    p = np.atleast_2d(np.asarray(points, dtype=float))
    visible = np.ones(len(p), dtype=bool) if near is None else p[:, 2] > near
    cx, cy = center
    return _to_pixels(cx + p[:, 0] * scale, cy - p[:, 1] * scale), visible


# ---------------------------------------------------------------- kamera nesnesi
class Camera:
    """Kameranın bütün ayarları tek yerde: nerede, nereye bakıyor, nasıl çiziyor.
    ortho=False: perspektif (focal kullanılır); ortho=True: ortografik (scale kullanılır)."""

    def __init__(self, eye, target=(0, 0, 0), up=(0, 1, 0), focal=120, center=(135, 240),
                 ortho=False, scale=20, near=NEAR):
        self.eye, self.target, self.up = eye, target, up
        self.focal, self.center, self.ortho, self.scale, self.near = focal, center, ortho, scale, near

    def view(self):
        """Dünya → kamera uzayı matrisi."""
        return look_at(self.eye, self.target, self.up)

    def project(self, cam_points):
        """Kamera uzayındaki noktaları piksele çevirir: (xy int, visible)."""
        if self.ortho:
            return project_orthographic(cam_points, self.scale, self.center, self.near)
        return project_perspective(cam_points, self.focal, self.center, self.near)
