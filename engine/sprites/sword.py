"""Küçük kılıç: chibi maskotun (16x24) elinde taşıyacağı boyda, 4 yön.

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
