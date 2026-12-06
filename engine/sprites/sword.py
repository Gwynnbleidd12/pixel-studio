"""Kılıçlar: chibi'nin küçük kılıcı (draw_sword) ve vampir şövalyenin iki el kılıcı
(draw_greatsword, dosyanın sonunda). İkisi de 4 yön.

Küçük kılıç: chibi maskotun (16x24) elinde taşıyacağı boyda.

Renkler: bıçak 'moon' (üst kenar) + 'light' (alt kenar, parlak), kabza 'brown',
balçak (koruma) 'mid'. Kontur bg0.

Yönler (kabzadan uca bakış):
  right       yatay, uç sağda (savurma anı)
  up          dikey, uç yukarıda (hazırlık: kılıç kaldırılmış)
  down_right  45°, uç sağ altta (takip: savurmanın bitişi)
  up_right    45°, uç sağ üstte
Her yönün bir 'tutma noktası' (GRIP) var: elin piksel koordinatı. Kılıç bu nokta
ele denk gelecek şekilde yapıştırılır; böylece poz değişince kılıç elden kopmaz.

    draw_sword(img, p, hand_x, hand_y, "right")
"""
from functools import lru_cache
from PIL import Image
from .grid import from_rows, outline, flip

# Yatay kılıç, uç sağda. w kabza, D balçak, N/l bıçak.
RIGHT = [
    "...D...........",
    "wwwDNNNNNNNNNN.",
    "wwwDlllllllllll",
    "...D...........",
]
GRIP_RIGHT = (1, 2)      # kabzanın ortası (+1 px kontur payı sonradan eklenir)


def _diag(p):
    """45° kılıç, uç sağ altta: piksel koordinatlarından çizilir (ızgara harfiyle değil),
    çünkü çapraz çizgiyi satır satır yazmak hataya açık."""
    size = 13
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = img.load()
    put = lambda x, y, role: px.__setitem__((x, y), p[role] + (255,))
    for i in range(3):                      # kabza: çapraz 3 piksel + kalınlık
        put(i, i, "brown"); put(i + 1, i, "brown")
    for x, y in ((4, 1), (3, 2), (2, 4), (1, 5), (4, 2), (2, 3)):   # balçak (bıçağa dik)
        put(x, y, "mid")
    for i in range(4, 12):                  # bıçak: üst kenar moon, alt kenar light
        put(i, i, "moon")
        put(i, i - 1 if i < 11 else i, "moon")
        put(i - 1, i, "light")
    put(12, 12, "light")                    # uç
    return img


GRIP_DIAG = (1, 1)


@lru_cache(maxsize=None)
def _frames_cached(p_items):
    p = dict(p_items)
    right = from_rows(RIGHT, p)
    diag = _diag(p)
    raw = {
        "right": (right, GRIP_RIGHT),
        "up": (right.transpose(Image.ROTATE_90), (GRIP_RIGHT[1], right.width - 1 - GRIP_RIGHT[0])),
        "down_right": (diag, GRIP_DIAG),
        "up_right": (diag.transpose(Image.FLIP_TOP_BOTTOM), (GRIP_DIAG[0], diag.height - 1 - GRIP_DIAG[1])),
    }
    out = {}
    for k, (im, (gx, gy)) in raw.items():
        big = Image.new("RGBA", (im.width + 2, im.height + 2), (0, 0, 0, 0))
        big.paste(im, (1, 1), im)
        out[k] = (outline(big, p["bg0"]), (gx + 1, gy + 1))
    return out


def sword_frames(p):
    """{yön: (RGBA görüntü, (tutma_x, tutma_y))}"""
    return _frames_cached(tuple(sorted(p.items())))


def draw_sword(img, p, hand_x, hand_y, pose="right", facing="right"):
    """Kılıcı, tutma noktası (hand_x, hand_y) pikseline denk gelecek şekilde yapıştırır."""
    im, (gx, gy) = sword_frames(p)[pose]
    if facing == "left":
        im, gx = flip(im), im.width - 1 - gx
    img.paste(im, (hand_x - gx, hand_y - gy), im)
    return (hand_x - gx, hand_y - gy, hand_x - gx + im.width - 1, hand_y - gy + im.height - 1)


# ============================================================ İKİ EL KILICI (greatsword)
# Vampir şövalyenin (knight_mascot) lanetli kılıcı. Yukarıdaki küçük kılıç (chibi'nin)
# değişmez. Ölçüler (yatay hali): topuz 2 + kabza 6 + balçak 3 + bıçak 38 = 49 px;
# bıçak 4 px kalın, balçak 10 px geniş. Tutma noktası ve ölçüler eski bordo kılıçla aynı
# (knight_mascot'un pozları değişmeden oturur).
#   bıçak   koyu çelik: gövde mid, ortada bg2 oluk, üst kenar light, alt kenar moon
#           parlama çizgisi; içinden main/main2 ince, dallanan çatlak damarlar, birkaç
#           noktada 1 px glow. Damarlar bıçağın ~%15'i: metal baskın kalır. Kontur bg0.
#   balçak  brown, kenarlarda moon; uçları bıçağa doğru kıvrık, ortada main2 taş
#   kabza   brown + bg2 sargı, topuz brown + moon
GS_BLADE = 38
GS_LENGTH = 2 + 6 + 3 + GS_BLADE         # 49

# Damarlar: (bıçak pikseli b, eksene dik d) -> rol. d: -2 üst kenar, -1 ve 0 iç, 1 alt kenar.
# Üç çatlak; her biri iç satırlarda kıvrılır, bir iki yerde kenara dal verir.
_VEINS = {}
for _b, _d, _r in [
        (2, 0, "main"), (3, 0, "main"), (4, -1, "main"), (5, -1, "main2"), (6, -1, "main"),
        (6, 0, "main"), (7, 1, "main"), (8, 0, "main"), (5, -2, "glow"),            # 1. damar
        (13, -1, "main"), (14, -1, "main"), (15, 0, "main2"), (16, 0, "main"), (17, 0, "main"),
        (17, -1, "main"), (18, -2, "main"), (19, 0, "main"), (20, 0, "main2"), (21, -1, "main"),
        (16, 1, "glow"),                                                              # 2. damar
        (26, 0, "main"), (27, -1, "main"), (28, -1, "main2"), (29, 0, "main"), (30, 0, "main"),
        (29, 1, "main"), (31, -1, "glow")]:                                           # 3. damar
    _VEINS[(_b, _d)] = _r


def _gs_role(a, d):
    """Yatay iki el kılıcında (a: topuzdan uca piksel, d: eksene dik) pikselin rolü."""
    if a < 0:
        return None
    if a < 2:                                       # topuz
        if d in (-1, 0) or (a == 1 and d in (-2, 1)):
            return "moon" if (a, d) == (1, -2) else "brown"
        return None
    if a < 8:                                       # kabza: brown, bg2 sargı
        if d in (-1, 0):
            return "bg2" if (a + d) % 3 == 0 else "brown"
        return None
    if a < 11:                                      # balçak: 10 px, süslü
        if not -5 <= d <= 4:
            return None
        if d in (-5, 4):                            # uçlar bıçağa doğru kıvrılır
            return "moon" if a == 10 else ("brown" if a == 9 else None)
        if a == 9 and d in (-1, 0):
            return "main2"                          # taş
        if a == 10:
            return "moon" if d in (-4, 3) else "brown"
        return "moon" if d in (-4, 3) else "brown"
    b = a - 11                                      # bıçak: 0 .. 37
    if b >= GS_BLADE:
        return None
    if b >= GS_BLADE - 2:                           # uç
        return ("light" if d == -1 else "moon") if d in (-1, 0) else None
    if b >= GS_BLADE - 6:                           # uca doğru daralır: kenar parlamaları sürer
        return {-1: "light", 0: "moon"}.get(d)
    if not -2 <= d <= 1:
        return None
    if (b, d) in _VEINS:
        return _VEINS[(b, d)]
    if b == 0 and d in (-1, 0):
        return "brown"                              # balçağın bıçağa inen dili
    if d == -2:
        return "light"
    if d == 1:
        return "moon"
    if d == 0 and 2 <= b <= GS_BLADE - 9:
        return "bg2"                                # oluk
    return "mid"


def _gs_right(p):
    img = Image.new("RGBA", (GS_LENGTH, 10), (0, 0, 0, 0))
    px = img.load()
    for a in range(GS_LENGTH):
        for y in range(10):
            r = _gs_role(a, y - 5)
            if r:
                px[a, y] = p[r] + (255,)
    return img


GS_GRIP_RIGHT = (5, 4)


def _gs_down_right(p):
    """45°, uç sağ altta: her piksel için eksen boyu a ve eksene dik d hesaplanır,
    yatay tarif (_gs_role) yuvarlanarak uygulanır (aynı uzunluk, kalınlık, renk düzeni)."""
    n = int(GS_LENGTH / 1.4142) + 8
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    px = img.load()
    for y in range(n):
        for x in range(n):
            r = _gs_role(int(round((x + y - 6) / 1.4142)), int(round((y - x) / 1.4142)))
            if r:
                px[x, y] = p[r] + (255,)
    return img


@lru_cache(maxsize=None)
def _gs_cached(p_items):
    p = dict(p_items)
    right = _gs_right(p)
    diag = _gs_down_right(p)
    gd = int(round((5 * 1.4142 + 6) / 2))          # çaprazda kabzanın ortası
    raw = {
        "right": (right, GS_GRIP_RIGHT),
        "up": (right.transpose(Image.ROTATE_90), (GS_GRIP_RIGHT[1], right.width - 1 - GS_GRIP_RIGHT[0])),
        "down_right": (diag, (gd, gd)),
        "up_right": (diag.transpose(Image.FLIP_TOP_BOTTOM), (gd, diag.height - 1 - gd)),
    }
    out = {}
    for k, (im, (gx, gy)) in raw.items():
        big = Image.new("RGBA", (im.width + 2, im.height + 2), (0, 0, 0, 0))
        big.paste(im, (1, 1), im)
        out[k] = (outline(big, p["bg0"]), (gx + 1, gy + 1))
    return out


def greatsword_frames(p):
    """{yön: (RGBA görüntü, (tutma_x, tutma_y))}: right, up, down_right, up_right."""
    return _gs_cached(tuple(sorted(p.items())))


def draw_greatsword(img, p, hand_x, hand_y, pose="right", facing="right"):
    """İki el kılıcını tutma noktası (hand_x, hand_y) pikseline denk gelecek şekilde
    yapıştırır. Dönen değer: kılıcın kutusu (x0, y0, x1, y1)."""
    im, (gx, gy) = greatsword_frames(p)[pose]
    if facing == "left":
        im, gx = flip(im), im.width - 1 - gx
    img.paste(im, (hand_x - gx, hand_y - gy), im)
    return (hand_x - gx, hand_y - gy, hand_x - gx + im.width - 1, hand_y - gy + im.height - 1)
