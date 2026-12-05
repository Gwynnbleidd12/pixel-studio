"""Yarış arabaları (yandan görünüm, sağa bakar): tabut kart (maskot), yarasa kart, hayalet kart.

Hiçbiri gerçek bir oyunun aracı değil; kendi tasarımımız.
Her kart 3 karelik tekerlek dönüşüyle gelir (jant çubukları 30° döner; 90° simetrik
olduğu için 3 kare tam bir tur gibi görünür). Tabut kartın egzozunda küçük duman puflar.

    f = kart_frames(p, "coffin")[i % 3]      # RGBA, 52x32
    draw_kart(img, p, "coffin", x, y, i)     # (x, y) sol üst
Tekerlek merkezleri WHEELS'te, oturma noktası (sürücünün başı) SEAT'te.
"""
import math
from functools import lru_cache
from PIL import Image, ImageDraw
from .grid import from_rows, outline, flip
from .chibi_mascot import chibi_frames
from .bat import bat_frames

W, H = 52, 32
WHEELS = ((15, 26), (41, 26))
R_WHEEL = 4


def _wheel(d, p, cx, cy, k):
    """Lastik (bg1) + jant (moon) + 2 çubuk; k: dönüş karesi (0-2)."""
    d.ellipse((cx - R_WHEEL, cy - R_WHEEL, cx + R_WHEEL, cy + R_WHEEL), fill=p["bg1"])
    d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=p["mid"])
    a = math.radians(30 * k)
    for s in (0, math.pi / 2):
        dx, dy = round(math.cos(a + s) * 3), round(math.sin(a + s) * 3)
        d.line((cx - dx, cy - dy, cx + dx, cy + dy), fill=p["moon"])
    d.point((cx, cy), fill=p["light"])


def _paste(img, spr, x, y):
    img.alpha_composite(spr, (x, y)) if spr.mode == "RGBA" else img.paste(spr, (x, y))


# ---------------------------------------------------------------- TABUT KART
def _coffin(p, k, driver):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # sürücü: onaylı chibi'nin baş + omuz kısmı (ilk 16 satır) tabutun içinden çıkar
    top = driver.crop((0, 0, 16, 16))
    img.alpha_composite(top, (22, 3))
    d = ImageDraw.Draw(img)
    # tabut gövdesi (yandan): uçları sivrilen altıgen; ön (sağ) uç daha uzun
    body = [(7, 17), (12, 14), (44, 14), (49, 18), (46, 23), (10, 23)]
    d.polygon(body, fill=p["brown"])
    d.line((12, 14, 44, 14), fill=p["light"])               # kapak kenarı (açık tabut ağzı)
    d.line((8, 18, 48, 18), fill=p["mid"])                  # yan çıta
    d.line((10, 23, 46, 23), fill=p["mid"])
    for hx in (17, 29, 38):                                 # gümüş kulplar
        d.rectangle((hx, 20, hx + 2, 21), fill=p["moon"])
    d.rectangle((44, 16, 45, 17), fill=p["accent"])         # ön far
    d.rectangle((3, 20, 7, 21), fill=p["mid"])              # egzoz borusu
    d.point((3, 20), fill=p["bg0"])
    for cx, cy in WHEELS:
        _wheel(d, p, cx, cy, k)
    img = outline(img, p["bg0"])
    # egzoz dumanı: konturdan sonra, yumuşak dursun diye konturlu değil
    d = ImageDraw.Draw(img)
    for i, (sx, sy, r) in enumerate(((1, 18, 1), (0, 15, 1))):
        if (k + i) % 3 != 2:
            d.ellipse((sx - r + (k % 2), sy - r - k, sx + r + (k % 2), sy + r - k), fill=p["mid"] + (255,))
    return img


# ---------------------------------------------------------------- YARASA KART
def _bat(p, k, bat):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    img.alpha_composite(bat, (20, 5))
    d = ImageDraw.Draw(img)
    # alçak kama gövde, arkada kanat gibi iki yüzgeç
    body = [(6, 16), (16, 15), (24, 13), (36, 14), (50, 20), (47, 23), (8, 23)]
    d.polygon(body, fill=p["main"])
    d.polygon([(6, 16), (3, 10), (12, 15)], fill=p["main_dk"])      # arka yüzgeç
    d.polygon([(10, 15), (9, 11), (16, 15)], fill=p["main_dk"])
    d.line((16, 18, 46, 20), fill=p["main2"])                       # yan şerit
    d.rectangle((47, 19, 48, 20), fill=p["main2"])                  # kırmızı far
    for cx, cy in WHEELS:
        _wheel(d, p, cx, cy, k)
    return outline(img, p["bg0"])


# ---------------------------------------------------------------- HAYALET KART
GHOST = [  # 12x13 çarşaf hayalet
    "....llll....",
    "..llllllll..",
    ".llllllllll.",
    ".llBBllBBll.",
    "lllBBllBBlll",
    "llllllllllll",
    "lllllBBlllll",
    "llllllllllll",
    "llllllllllll",
    "NlllllllllNl",
    "NNllllllNNll",
    ".NNllNllNN.N",
    "..N..N..N...",
]


def _ghost(p, k):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = from_rows(GHOST, p)
    img.alpha_composite(g, (21, 2 + (1 if k == 1 else 0)))         # süzülür
    d = ImageDraw.Draw(img)
    body = [(7, 16), (40, 15), (49, 19), (47, 23), (8, 23)]          # yuvarlak hatlı gövde
    d.polygon(body, fill=p["night"])
    d.line((9, 16, 40, 16), fill=p["moon"])
    d.line((12, 20, 44, 20), fill=p["moon"])
    d.rectangle((46, 18, 47, 19), fill=p["glow"])
    for cx, cy in WHEELS:
        _wheel(d, p, cx, cy, k)
    return outline(img, p["bg0"])


@lru_cache(maxsize=None)
def _cached(p_items, kind, facing):
    p = dict(p_items)
    if kind == "coffin":
        drv = chibi_frames(p)["idle"][0]
        frames = [_coffin(p, k, drv) for k in range(3)]
    elif kind == "bat":
        flaps = bat_frames(p)["flap"]
        frames = [_bat(p, k, flaps[(0, 1, 2)[k]]) for k in range(3)]
    elif kind == "ghost":
        frames = [_ghost(p, k) for k in range(3)]
    else:
        raise KeyError(kind)
    return [flip(f) for f in frames] if facing == "left" else frames


def kart_frames(p, kind="coffin", facing="right"):
    """kind: 'coffin' (maskot), 'bat', 'ghost'. 3 kare (tekerlek dönüşü)."""
    return _cached(tuple(sorted(p.items())), kind, facing)


def draw_kart(img, p, kind, x, y, i=0, facing="right"):
    f = kart_frames(p, kind, facing)[i % 3]
    img.paste(f, (int(x), int(y)), f)
