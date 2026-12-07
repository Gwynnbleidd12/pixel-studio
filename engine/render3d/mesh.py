"""render3d mesh: köşeler, üçgenler, kenarlar; hazır şekiller, .obj okuma, tel kafes çizimi.

Yüz yönü kuralı: üçgen (a, b, c) için cross(b-a, c-a) objenin DIŞINA bakar.
Bütün hazır şekiller ve load_obj bu kurala uyar (aşama 3'te arka yüz eleme bunu kullanacak).

    cube = make_cube(2)
    cam = Camera(eye=(3, 2.5, -5))
    draw_wireframe(img, p, cube, rotate_y(0.5), cam, "moon")
"""
import numpy as np
from PIL import ImageDraw

from .math3d import compose, transform_points


class Mesh:
    """vertices (N,3) float, faces (M,3) int üçgen indeksleri, edges (K,2) int kenarlar.
    edges verilmezse üçgenlerden türetilir (her üçgen kenarı bir kez)."""

    def __init__(self, vertices, faces, edges=None, polygon_of=None):
        self.vertices = np.asarray(vertices, dtype=float).reshape(-1, 3)
        self.faces = np.asarray(faces, dtype=int).reshape(-1, 3)
        self.edges = (edges_from_polygons(self.faces) if edges is None
                      else np.asarray(edges, dtype=int).reshape(-1, 2))
        # polygon_of[i]: i. üçgen hangi orijinal yüzden geldi (küpte 0-5); renk vermek için
        self.polygon_of = (np.arange(len(self.faces)) if polygon_of is None
                           else np.asarray(polygon_of, dtype=int))

    @classmethod
    def from_polygons(cls, vertices, polygons):
        """Dörtgen (ya da daha çok köşeli) yüzlerden mesh: yüzler üçgenlere bölünür,
        kenarlar ise ORİJİNAL yüzlerin çevresinden alınır. Böylece küpün yüzünde
        köşegen çizgi görünmez: küp 12 üçgen ama 12 kenar."""
        owner = [k for k, poly in enumerate(polygons) for _ in range(len(poly) - 2)]
        return cls(vertices, triangulate(polygons), edges_from_polygons(polygons), owner)

    def roles_per_polygon(self, roles):
        """Her orijinal yüze bir palet rolü → her üçgene rol listesi.
        make_cube için sıra: ön, arka, sol, sağ, alt, üst."""
        return [roles[k] for k in self.polygon_of]

    def __repr__(self):
        return f"Mesh({len(self.vertices)} köşe, {len(self.faces)} üçgen, {len(self.edges)} kenar)"


def triangulate(polygons):
    """Yelpaze bölme: (a,b,c,d) → (a,b,c) + (a,c,d). Dışbükey yüzler için doğru, yönü korur."""
    tris = []
    for poly in polygons:
        for i in range(1, len(poly) - 1):
            tris.append((poly[0], poly[i], poly[i + 1]))
    return np.array(tris, dtype=int).reshape(-1, 3)


def edges_from_polygons(polygons):
    """Yüz çevrelerinden tekrarsız kenar listesi. (3,1) ile (1,3) aynı kenar sayılır."""
    seen = set()
    for poly in polygons:
        poly = list(poly)
        for a, b in zip(poly, poly[1:] + poly[:1]):
            seen.add((min(a, b), max(a, b)))
    return np.array(sorted(seen), dtype=int).reshape(-1, 2)


# ---------------------------------------------------------------- hazır şekiller
def make_cube(size=1.0):
    """Merkezi orijinde, kenarı size olan küp: 8 köşe, 12 üçgen, 12 kenar."""
    h = size / 2
    v = [(-h, -h, -h), (h, -h, -h), (h, h, -h), (-h, h, -h),   # 0-3: ön (z-)
         (-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h)]       # 4-7: arka (z+)
    quads = [(0, 3, 2, 1),   # ön, z-
             (4, 5, 6, 7),   # arka, z+
             (0, 4, 7, 3),   # sol, x-
             (1, 2, 6, 5),   # sağ, x+
             (0, 1, 5, 4),   # alt, y-
             (3, 7, 6, 2)]   # üst, y+
    return Mesh.from_polygons(v, quads)


def make_pyramid(size=1.0):
    """Kare tabanlı piramit: taban size x size, yükseklik size, merkez orijinde.
    5 köşe, 6 üçgen (taban 2 + yan 4), 8 kenar."""
    h = size / 2
    v = [(-h, -h, -h), (h, -h, -h), (h, -h, h), (-h, -h, h), (0, h, 0)]
    polys = [(0, 1, 2, 3),                                   # taban, y-
             (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)]     # yanlar
    return Mesh.from_polygons(v, polys)


def make_plane(w=1.0, d=1.0):
    """y=0'da yatan, yüzü yukarı (+y) bakan dikdörtgen: w genişlik (x), d derinlik (z)."""
    x, z = w / 2, d / 2
    v = [(-x, 0, -z), (x, 0, -z), (x, 0, z), (-x, 0, z)]
    return Mesh.from_polygons(v, [(0, 3, 2, 1)])


def make_sphere(radius=1.0, rings=16, segments=16):
    """UV küre (dünya küresi gibi): rings enlem bandı, segments boylam dilimi.
    Kutuplarda üçgen, aradaki bantlarda dörtgen. 16x16: 242 köşe, 480 üçgen.
    Flat shading'de yüzler tek tek görünür; ay ya da top için rings/segments küçük tutulabilir."""
    v = [(0.0, radius, 0.0)]                                   # 0: kuzey kutbu
    for i in range(1, rings):
        theta = np.pi * i / rings                              # yukarıdan açı
        y, rr = radius * np.cos(theta), radius * np.sin(theta)
        for j in range(segments):
            phi = 2 * np.pi * j / segments
            v.append((rr * np.cos(phi), y, rr * np.sin(phi)))
    v.append((0.0, -radius, 0.0))                              # son: güney kutbu
    bottom = len(v) - 1

    def ring(i, j):                                            # i. bandın j. köşesi (1 ≤ i < rings)
        return 1 + (i - 1) * segments + j % segments

    polys = []
    for j in range(segments):
        polys.append((0, ring(1, j + 1), ring(1, j)))                        # kuzey kapağı
        for i in range(1, rings - 1):
            polys.append((ring(i, j), ring(i, j + 1), ring(i + 1, j + 1), ring(i + 1, j)))
        polys.append((ring(rings - 1, j), ring(rings - 1, j + 1), bottom))   # güney kapağı
    return Mesh.from_polygons(v, polys)


# ---------------------------------------------------------------- .obj okuma
def load_obj(path, flip_z=True):
    """Basit .obj okur: sadece 'v' ve 'f' satırları, gerisi atlanır.
    'f 1/2/3' gibi yazımlarda ilk sayı (köşe) alınır; negatif indeks sondan sayar.
    flip_z=True: Blender/OBJ sağ elli (z izleyiciye doğru), biz z ileri kullanıyoruz;
    z'nin işareti çevrilir ve yüz sırası ters çevrilir ki yüzler yine dışa baksın."""
    verts, polys = [], []
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if not parts:
                continue
            if parts[0] == "v":
                verts.append([float(x) for x in parts[1:4]])
            elif parts[0] == "f":
                idx = []
                for tok in parts[1:]:
                    i = int(tok.split("/")[0])
                    idx.append(len(verts) + i if i < 0 else i - 1)   # OBJ 1'den sayar
                if len(idx) >= 3:
                    polys.append(idx)
    verts = np.array(verts, dtype=float).reshape(-1, 3)
    if flip_z:
        verts[:, 2] *= -1
        polys = [p[::-1] for p in polys]
    return Mesh.from_polygons(verts, polys)


# ---------------------------------------------------------------- tel kafes
def _clip_near(a, b, near):
    """Kamera uzayında a-b kenarını near düzlemine kırpar. İkisi de arkadaysa None."""
    za, zb = a[2], b[2]
    if za <= near and zb <= near:
        return None
    if za <= near:
        a = a + (b - a) * (near + 1e-6 - za) / (zb - za)
    elif zb <= near:
        b = b + (a - b) * (near + 1e-6 - zb) / (za - zb)
    return a, b


def draw_wireframe(img, p, mesh, model, camera, role="light"):
    """Mesh'in kenarlarını 1 piksel, anti-aliasing'siz çizer.
    model: objenin dünyadaki dönüşümü (3x3 ya da 4x4), camera: camera.Camera,
    role: palet rolü (örn. "moon"); renk p[role]'den gelir, başka renk kullanılmaz."""
    color = p[role]
    cam_pts = transform_points(compose(camera.view(), model), mesh.vertices)
    draw = ImageDraw.Draw(img)
    for i, j in mesh.edges:
        seg = _clip_near(cam_pts[i], cam_pts[j], camera.near)
        if seg is None:
            continue
        xy, _ = camera.project(np.array(seg))
        draw.line([tuple(xy[0]), tuple(xy[1])], fill=color, width=1)
