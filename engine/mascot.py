# Kod MIT lisanslıdır. Maskot karakteri (engine/mascot.py içindeki tasarım ve
# ifadeleri), Gwynbleiddev adı ve kanal markası MIT kapsamı dışındadır, tüm
# hakları saklıdır.
"""Maskot sprite'ı v3 (48x56, önden görünüm). Kurallar: docs/BRAND.md.

Renkler palet rollerinden gelir (p = pal("blood_coal") gibi). Kullanım:
    draw_mascot(img, p, x, y, expression="talk", scale=2)
"""
from PIL import Image, ImageDraw
import numpy as np

W, H = 48, 56


def base(p, mouth="closed", blink=False, cape=0):
    """Büst sprite'ı: gövde, yaka, baş katmanı, rozet."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # cloak body
    d.polygon([(2, 56), (6, 44), (14, 39), (34, 39), (42, 44), (46, 56)], fill=p["main"])
    d.polygon([(2 + cape, 56), (5, 47), (9, 44), (12, 56)], fill=p["main_dk"])
    d.polygon([(46 - cape, 56), (43, 47), (39, 44), (36, 56)], fill=p["main_dk"])
    d.line([(7, 45), (13, 41)], fill=p["main2"])
    # tunic V
    d.polygon([(17, 40), (31, 40), (27, 56), (21, 56)], fill=p["cloth"])
    d.line([(24, 43), (24, 56)], fill=p["cloth_hi"])
    collar(d, p)
    layer = head(p, mouth, blink)
    img.paste(layer, (0, 0), layer)
    cursor_pin(img, p, 6, 46)
    return outline(img, p)


def collar(d, p, ox=0, oy=0):
    """Yüksek, sivri yaka (başın arkasında kalır). ox, oy: büst koordinatlarına kayma."""
    o = lambda pts: [(x + ox, y + oy) for x, y in pts]
    d.polygon(o([(10, 44), (5, 21), (9, 24), (17, 37)]), fill=p["main"])
    d.polygon(o([(38, 44), (43, 21), (39, 24), (31, 37)]), fill=p["main"])
    d.polygon(o([(9, 40), (6, 25), (14, 36)]), fill=p["main_dk"])
    d.polygon(o([(39, 40), (42, 25), (34, 36)]), fill=p["main_dk"])
    d.line(o([(5, 21), (9, 38)]), fill=p["main2"])


def head(p, mouth="closed", blink=False, gaze="ahead"):
    """Baş katmanı (48x56, şeffaf): kulaklar, saç, boyun, yüz, ifade, öndeki saç tutamları.
    Büst ve tam boy karakter aynı katmanı kullanır, bu yüzden yüz ve saç her yerde birebir aynıdır."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # ears FIRST, so the hair covers them and only the tips poke out
    d.polygon([(17, 20), (9, 12), (12, 19), (17, 23)], fill=p["skin"])
    d.polygon([(30, 20), (38, 12), (35, 19), (30, 23)], fill=p["skin_sh"])
    # long hair behind (narrower than v1)
    d.rectangle((13, 15, 17, 46), fill=p["hair"])
    d.rectangle((30, 15, 34, 46), fill=p["hair"])
    # neck
    d.rectangle((21, 31, 26, 40), fill=p["skin_sh"])
    d.polygon([(21, 37), (23, 41), (26, 37)], fill=p["skin_dk"])
    # face (smaller than v1)
    d.ellipse((16, 13, 31, 34), fill=p["skin"])
    d.polygon([(29, 18), (31, 23), (29, 31), (27, 33)], fill=p["skin_sh"])
    d.point((19, 29), fill=p["skin_sh"]); d.point((28, 29), fill=p["skin_sh"])
    # hair cap + bangs (smaller)
    d.ellipse((15, 8, 32, 21), fill=p["hair"])
    d.polygon([(15, 14), (17, 22), (19, 16), (22, 21), (24, 15), (26, 21), (28, 16), (30, 22), (32, 14)],
              fill=p["hair"])
    d.line([(19, 10), (24, 8)], fill=p["hair_hi"])
    d.line([(26, 9), (29, 11)], fill=p["hair_hi"])
    # white streak
    d.line([(20, 8), (18, 15)], fill=p["streak"])
    d.line([(19, 9), (17, 16)], fill=p["streak"])
    d.line([(18, 15), (18, 21)], fill=p["streak"])
    d.line([(17, 16), (16, 20)], fill=p["moon"])
    # brows
    d.line([(18, 22), (21, 23)], fill=p["lid"])
    d.line([(26, 23), (29, 22)], fill=p["lid"])
    # eyes
    if blink:
        d.line([(18, 25), (21, 25)], fill=p["lid"])
        d.line([(26, 25), (29, 25)], fill=p["lid"])
    elif gaze == "down":   # aşağı bakış: kapaklar yarı inik, iris bir piksel aşağıda
        for x0 in (18, 26):
            d.line([(x0, 25), (x0 + 3, 25)], fill=p["lid"])
            d.rectangle((x0 + 1, 26, x0 + 2, 26), fill=p["accent"])
            d.point((x0, 26), fill=p["lid"]); d.point((x0 + 3, 26), fill=p["skin_sh"])
    else:
        for x0 in (18, 26):
            d.line([(x0, 24), (x0 + 3, 24)], fill=p["lid"])
            d.rectangle((x0 + 1, 25, x0 + 2, 25), fill=p["accent"])
            d.point((x0 + 1, 25), fill=p["glow"])
            d.point((x0, 25), fill=p["lid"]); d.point((x0 + 3, 25), fill=p["skin_sh"])
    # nose + mouth
    d.point((24, 28), fill=p["skin_sh"]); d.point((24, 29), fill=p["skin_dk"])
    if mouth == "closed":
        d.line([(22, 31), (25, 31)], fill=p["skin_dk"])
    elif mouth == "open":
        d.rectangle((22, 31, 25, 32), fill=p["lid"])
        d.point((22, 31), fill=p["fang"]); d.point((25, 31), fill=p["fang"])  # fangs
    elif mouth == "smirk":
        d.line([(22, 31), (24, 31)], fill=p["skin_dk"]); d.point((25, 30), fill=p["skin_dk"])
    # front hair strands over shoulders
    d.polygon([(13, 25), (17, 27), (18, 45), (15, 49), (13, 43)], fill=p["hair"])
    d.polygon([(34, 25), (30, 27), (29, 45), (32, 49), (34, 43)], fill=p["hair"])
    d.line([(15, 31), (16, 43)], fill=p["hair_hi"]); d.line([(32, 31), (31, 43)], fill=p["hair_hi"])
    return img


CURSOR = ["X....", "XX...", "XOX..", "XOOX.", "XOOOX", "XOXXX", "XX..."]


def cursor_pin(img, p, x, y):
    """Pelerindeki amber cursor rozeti (maskotun imzası). (x, y): sol üst köşe."""
    for yy, row in enumerate(CURSOR):
        for xx, ch in enumerate(row):
            if ch == "X": img.putpixel((x + xx, y + yy), p["bg0"] + (255,))
            if ch == "O": img.putpixel((x + xx, y + yy), p["accent"] + (255,))


def outline(img, p):
    """Dolu alanı 1 px büyütür, yeni eklenen kenarı bg0 ile boyar."""
    a = np.array(img)
    alpha = a[:, :, 3] > 0
    pad = np.pad(alpha, 1)
    grown = pad[1:-1, 1:-1] | pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    a[grown & ~alpha] = p["bg0"] + (255,)
    return Image.fromarray(a)


EXPRESSIONS = {"idle": {}, "talk": {"mouth": "open"}, "blink": {"blink": True},
               "smirk": {"mouth": "smirk"}}
_cache = {}


def sprite(p, expression="idle"):
    """İfadenin RGBA sprite'ı. Palet + ifade başına bir kez çizilir, sonra cache'ten gelir."""
    key = (p["name"], expression)
    if key not in _cache:
        _cache[key] = base(p, **EXPRESSIONS[expression])
    return _cache[key]


def draw_mascot(img, p, x, y, expression="idle", scale=1):
    """Sprite'ı sol üst köşesi (x, y) olacak şekilde çizer. Alfa kanalı maske olarak kullanılır."""
    s = sprite(p, expression)
    if scale != 1:
        s = s.resize((W * scale, H * scale), Image.NEAREST)
    img.paste(s, (x, y), s)
