# Kod MIT lisanslıdır. Bu dosyadaki düşman tasarımı (ghoul), Gwynbleiddev adı ve kanal
# markası MIT kapsamı dışındadır, tüm hakları saklıdır (TRADEMARK.md).
"""Ghoul: etli, zombimsi hortlak düşman (video 004). Yaklaşık 28x36, sağa bakar.

İri ve yumuşak: kambur sırt, sarkık göbek, kalın kollar, kısa kalın bacaklar. Şövalyeden
(22x44) kısa ama daha geniş ve ağır. Kan, yara, parçalanma yok.

Renkler (yalnızca palet rolleri): soluk ölü ten moon, gölgeler bg2 ve mid; yırtık bordo
paçavralar main / main_dk; gözler main2 + 1 px glow (amber değil: amber maskotun gözü);
kontur bg0. Yeşil yok.

Çizim parametrik: gövde parçaları elips ve çokgen, her nokta ayak tabanının ortasına göre
(sx, sy) ile ölçeklenir. Böylece squash (ezilme) ve stretch (uzama) aynı çizimden çıkar.
Gölge: her parça kendi maskesiyle, ışık sağ üstten (maske 2 px kaydırılınca kalan hilal gölge).

Kareler:
  idle    2 kare: hafif nefes (göbek şişer, baş 1 px iner)
  hit     1 kare: gövde ezilmiş (squash), gözler kısık
  recover 1 kare: uzama (stretch), geri toplanma
Tuval 36x42 (squash/stretch payı); ayak tabanı her karede aynı satırda (FOOT_Y).
HITBOX sabittir: titreme ve squash/stretch yalnızca çizimdir.

    draw_ghoul(img, p, x, y, "idle", i, facing="left")     # (x, y) tuvalin sol üstü
    pose = ghoul_pose(t_after)                               # donma bittikten sonraki kare
"""
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw
from .grid import outline, flip

W, H = 36, 42
OX, OY = 4, 4                 # nominal (28x36) çizimin tuvaldeki kayması
FOOT_Y = OY + 36              # ayak tabanı (tuval satırı)
CX = OX + 14                  # ölçekleme ekseni (ayakların ortası)
HITBOX = (OX + 4, OY + 6, OX + 24, OY + 36)   # sabit çarpışma kutusu (tuval koordinatı)

# kare: (sx, sy, göz, nefes)
POSES = {
    "idle": [(1.0, 1.0, "open", 0), (1.03, 0.97, "open", 1)],
    "hit": [(1.2, 0.8, "squint", 0)],
    "recover": [(0.88, 1.12, "open", 0)],
}
# donma bittikten sonra jöle gibi toparlanma: squash -> stretch -> idle (kare sayısı)
RECOVER_SEQ = [("hit", 3), ("recover", 3)]


def ghoul_pose(t_after):
    """Donma bittikten t_after kare sonra hangi poz: önce 3 kare squash, sonra 3 kare
    stretch, sonra idle. t_after < 0 (donma sürüyor): 'hit'."""
    if t_after < 0:
        return "hit"
    for name, n in RECOVER_SEQ:
        if t_after < n:
            return name
        t_after -= n
    return "idle"


def _draw(p, sx, sy, eyes, breath):
    def T(x, y):
        return (CX + (x + OX - CX) * sx, FOOT_Y + (y + OY - FOOT_Y) * sy)

    def box(x0, y0, x1, y1):
        a, b = T(x0, y0), T(x1, y1)
        return (round(a[0]), round(a[1]), round(b[0]), round(b[1]))

    def poly(pts):
        return [tuple(round(v) for v in T(x, y)) for x, y in pts]

    layer = np.zeros((H, W, 3), np.uint8)
    solid = np.zeros((H, W), bool)

    def mask_of(shape, kind):
        m = Image.new("1", (W, H), 0)
        d = ImageDraw.Draw(m)
        (d.ellipse if kind == "ellipse" else d.polygon)(shape, fill=1)
        return np.array(m, bool)

    def paint(m, role):
        layer[m] = p[role]
        solid[m] = True

    def part(shape, kind, base="moon", shade="bg2", shift=(3, -3), deep="mid", line=True):
        """Parçayı boyar: ışıklı yer base, kaydırılmış maskenin dışında kalan hilal shade
        (ışık sağ üstten), alt kenarın 2 px'lik bandı deep. line: parça daha önce çizilmiş
        bir parçanın üstüne biniyorsa sınırına bg2 iç çizgi (parçalar birbirinden ayrılsın)."""
        m = mask_of(shape, kind)
        before = solid.copy()
        lit = np.roll(np.roll(m, shift[0], axis=1), shift[1], axis=0)
        paint(m, shade)
        paint(m & lit, base)
        if deep:
            low = np.roll(m, -2, axis=0)
            paint(m & ~low, deep)
        if line:
            inner = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
            paint(m & ~inner & before, "bg2")
        return m

    b = breath
    # arka kol (gövdenin arkasında, gölgede)
    part(box(0, 13, 7, 29), "ellipse", base="bg2", shade="mid", deep=None)
    # bacaklar ve ayaklar (kısa, kalın)
    part(box(6, 26, 12, 36), "ellipse", base="bg2", shade="mid", deep=None)
    part(box(14, 26, 20, 36), "ellipse")
    # kambur gövde
    part(box(2, 3, 21, 27), "ellipse")
    # sarkık göbek (nefeste 1 px şişer)
    part(box(8 - b, 15, 23 + b, 30 + b), "ellipse")
    # yırtık bordo paçavra: belde, alt kenarı tırtıklı
    rag = poly([(4, 21), (22, 22), (23, 26), (21, 30), (19, 27), (17, 31), (14, 28),
                (12, 31), (10, 28), (8, 30), (6, 27), (4, 28)])
    part(rag, "polygon", base="main", shade="main_dk", shift=(0, -2), deep=None)
    # omuzdan inen yırtık şerit (kamburun üstünden)
    sash = poly([(6, 5), (10, 4), (17, 19), (16, 22), (13, 22)])
    part(sash, "polygon", base="main", shade="main_dk", shift=(1, -1), deep=None)
    # baş: kamburun önünde, sırttan aşağıda (öne eğik), kel
    head = box(16, 7 + b, 27, 18 + b)
    part(head, "ellipse", deep=None)
    # ön kol: kalın, öne sarkık; el iri
    arm = poly([(14, 13), (20, 13), (24, 26), (19, 27)])
    part(arm, "polygon", deep=None)
    part(box(18, 24, 26, 32), "ellipse")

    img = Image.fromarray(np.dstack([layer, (solid * 255).astype(np.uint8)]), "RGBA").copy()
    px = img.load()

    def put(x, y, role):
        X, Y = (round(v) for v in T(x, y))
        if 0 <= X < W and 0 <= Y < H:
            px[X, Y] = p[role] + (255,)

    # yüz: kaş çıkıntısı (bg2), gözler, ağız
    for x in range(20, 27):
        put(x, 11 + b, "bg2")
    if eyes == "squint":
        for x in (21, 22, 24, 25):
            put(x, 12 + b, "main2")
    else:
        put(21, 12 + b, "main2"); put(22, 12 + b, "glow"); put(25, 12 + b, "main2")
    for x in range(21, 26):
        put(x, 15 + b, "mid")
    put(25, 16 + b, "mid")                         # sarkık çene
    return outline(img, p["bg0"])


@lru_cache(maxsize=None)
def _frames_cached(p_items, facing):
    p = dict(p_items)
    out = {k: [_draw(p, *spec) for spec in v] for k, v in POSES.items()}
    if facing == "left":
        out = {k: [flip(f) for f in v] for k, v in out.items()}
    return out


def ghoul_frames(p, facing="right"):
    """{"idle": [2], "hit": [1], "recover": [1]} RGBA (36x42 tuval)."""
    return _frames_cached(tuple(sorted(p.items())), facing)


def hitbox(x, y, facing="right"):
    """Tuvali (x, y)'ye çizilmiş ghoul'un sabit çarpışma kutusu (sahne koordinatı)."""
    x0, y0, x1, y1 = HITBOX
    if facing == "left":
        x0, x1 = W - 1 - x1, W - 1 - x0
    return (x + x0, y + y0, x + x1, y + y1)


def draw_ghoul(img, p, x, y, pose="idle", i=0, facing="right", shake=(0, 0)):
    """(x, y) = tuvalin sol üstü (ayak tabanı y + FOOT_Y). shake: yalnızca çizim kayması."""
    seq = ghoul_frames(p, facing)[pose]
    f = seq[i % len(seq)]
    img.paste(f, (x + shake[0], y + shake[1]), f)
