"""İki el kılıcı (greatsword): vampir şövalyenin (knight_mascot, 22x44) görkemli kılıcı, 4 yön.

engine/sprites/sword.py'deki küçük kılıç (chibi'nin) değişmez; bu ayrı bir sprite.

Ölçüler (yatay hali): topuz 2 + kabza 6 + balçak 3 + bıçak 38 = 49 px; bıçak 4 px kalın,
balçak 10 px geniş. Renkler yalnızca palet rolleri:
  bıçak    dolgu main, tek kenarda main2 parlama çizgisi, ortada main_dk oluk,
           uçta 2 px glow parıltısı; dış kontur bg0
  balçak   brown + bıçak tarafında ince moon kenar
  kabza    brown, topuz brown + 1 px moon
Yönler (kabzadan uca): right, up, down_right, up_right. Her yönün tutma noktası (GRIP)
elin pikselidir; kılıç bu nokta ele denk gelecek şekilde yapıştırılır.

    draw_greatsword(img, p, hand_x, hand_y, "up_right", facing="left")
"""
from functools import lru_cache
from PIL import Image
from .grid import outline, flip

BLADE = 38
LENGTH = 2 + 6 + 3 + BLADE          # 49


def _role(a, d):
    """Yatay kılıçta (a: kabzadan uca piksel, d: eksene dik, -2 üst kenar ... 1 alt kenar)
    pikselin rolü; boşsa None. Çapraz yönler de aynı tarifi kullanır."""
    if a < 0:
        return None
    if a < 2:                                       # topuz
        if d in (-1, 0) or (a == 1 and d in (-2, 1)):
            return "moon" if (a, d) == (1, -2) else "brown"
        return None
    if a < 8:                                       # kabza
        return "brown" if d in (-1, 0) else None
    if a < 11:                                      # balçak: 10 px geniş, 3 px kalın
        if -5 <= d <= 4:
            return "moon" if a == 10 else "brown"   # moon kenar bıçak tarafında
        return None
    b = a - 11                                      # bıçak: 0 .. 37
    if b >= BLADE:
        return None
    if b >= BLADE - 2:                              # uç: 2 px glow
        return "glow" if d in (-1, 0) else None
    if b >= BLADE - 6 and d not in (-1, 0):         # uca doğru daralır
        return None
    if d == -2:
        return "main2"                              # parlama kenarı
    if d == 0 and 2 <= b <= BLADE - 10:
        return "main_dk"                            # oluk
    if -2 <= d <= 1:
        return "main"
    return None


def _right(p):
    img = Image.new("RGBA", (LENGTH, 10), (0, 0, 0, 0))
    px = img.load()
    for a in range(LENGTH):
        for y in range(10):
            r = _role(a, y - 5)
            if r:
                px[a, y] = p[r] + (255,)
    return img


GRIP_RIGHT = (5, 4)


def _down_right(p):
    """45°, uç sağ altta. Her piksel için eksen boyunca uzaklık a = (x+y)/√2 ve eksene
    dik uzaklık d = (x-y)/√2 hesaplanır, yatay tarif (_role) yuvarlanarak uygulanır:
    çapraz kılıç yatayla aynı uzunluk ve kalınlıkta, aynı renk düzeninde olur."""
    n = int(LENGTH / 1.4142) + 8
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    px = img.load()
    for y in range(n):
        for x in range(n):
            a = (x + y - 6) / 1.4142
            d = (y - x) / 1.4142            # üst-sağ kenar = parlama tarafı (d < 0)
            r = _role(int(round(a)), int(round(d)))
            if r:
                px[x, y] = p[r] + (255,)
    return img


@lru_cache(maxsize=None)
def _frames_cached(p_items):
    p = dict(p_items)
    right = _right(p)
    diag = _down_right(p)
    # çaprazda tutma noktası: kabzanın ortası (a = 5, d = 0)
    gd = int(round((5 * 1.4142 + 6) / 2))
    raw = {
        "right": (right, GRIP_RIGHT),
        "up": (right.transpose(Image.ROTATE_90), (GRIP_RIGHT[1], right.width - 1 - GRIP_RIGHT[0])),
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
    """{yön: (RGBA görüntü, (tutma_x, tutma_y))}"""
    return _frames_cached(tuple(sorted(p.items())))


def draw_greatsword(img, p, hand_x, hand_y, pose="right", facing="right"):
    """Kılıcı, tutma noktası (hand_x, hand_y) pikseline denk gelecek şekilde yapıştırır.
    Dönen değer: kılıcın kutusu (x0, y0, x1, y1)."""
    im, (gx, gy) = greatsword_frames(p)[pose]
    if facing == "left":
        im, gx = flip(im), im.width - 1 - gx
    img.paste(im, (hand_x - gx, hand_y - gy), im)
    return (hand_x - gx, hand_y - gy, hand_x - gx + im.width - 1, hand_y - gy + im.height - 1)
