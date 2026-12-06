"""Vuruş kıvılcımı (hit spark): 4 kare, 17x17, merkez (8, 8).

  0: çarpma anı. Küçük dolu yıldız (glow merkez, light kollar): en parlak kare
  1: 8 ışın dışa fırlar (iç light, dış uç glow)
  2: ışınlar kopar, uzaklaşır ve incelir
  3: dağılan birkaç kıvılcım noktası
amber=True: dış uçlar accent (amber) olur; videoda 'tek amber vurgu' istenen yerde kullanılır.
Sadece palet rolleri; ara renk ya da saydamlık yok (piksel ya vardır ya yoktur).

    f = spark_frames(p)[age]           # age 0-3, sonra kıvılcım biter
    img.paste(f, (cx - 8, cy - 8), f)
"""
from functools import lru_cache
from PIL import Image
from .grid import outline

SIZE, C = 17, 8
FRAMES = 4
_DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]


def _frame(p, k, amber):
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    px = img.load()
    tip = "accent" if amber else "glow"

    def put(x, y, role):
        if 0 <= x < SIZE and 0 <= y < SIZE:
            px[x, y] = p[role] + (255,)

    if k == 0:
        for dx, dy in _DIRS:
            n = 3 if dx == 0 or dy == 0 else 2           # düz kollar uzun, çaprazlar kısa
            for i in range(1, n + 1):
                put(C + dx * i, C + dy * i, "light" if i < n else tip)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                put(C + dx, C + dy, "glow")
        put(C, C, "light")
    elif k == 1:
        for j, (dx, dy) in enumerate(_DIRS):
            a, b = (2, 7) if dx == 0 or dy == 0 else (2, 5)
            for i in range(a, b + 1):
                put(C + dx * i, C + dy * i, tip if i >= b - 1 else "light")
        put(C, C, "glow")
    elif k == 2:
        for j, (dx, dy) in enumerate(_DIRS):
            a, b = (5, 8) if dx == 0 or dy == 0 else (4, 6)
            for i in range(a, b + 1):
                put(C + dx * i, C + dy * i, tip if i == b else "light")
    else:
        for j, (dx, dy) in enumerate(_DIRS):
            r = 8 if dx == 0 or dy == 0 else 6
            if j % 2 == 0:
                put(C + dx * r, C + dy * r, tip)
            else:
                put(C + dx * (r - 1), C + dy * (r - 1), "light")
    # sadece ilk iki karede kontur: dağılan noktalar konturla kalın görünmesin
    return outline(img, p["bg0"]) if k < 2 else img


@lru_cache(maxsize=None)
def _cached(p_items, amber):
    p = dict(p_items)
    return [_frame(p, k, amber) for k in range(FRAMES)]


def spark_frames(p, amber=False):
    return _cached(tuple(sorted(p.items())), amber)


def draw_spark(img, p, cx, cy, age, amber=False):
    """age: kıvılcımın başından beri kare (0-3 çizilir). Döndürür: çizildi mi."""
    if not 0 <= age < FRAMES:
        return False
    f = spark_frames(p, amber)[age]
    img.paste(f, (cx - C, cy - C), f)
    return True


# ---------------------------------------------------------------- METAL PARILTISI (glint)
# Ete vuruşta büyük kıvılcım yerine (video 004, zombi): kılıcın kenarında küçük, kısa
# bir metal parıltısı. 3 kare, 7x7, merkez (3, 3). Yukarıdaki spark_frames değişmez.
#   0: artı biçiminde parıltı (light kollar, glow merkez)
#   1: küçülen çarpı (moon)
#   2: tek nokta
GLINT_SIZE, GC = 7, 3
GLINT_FRAMES = 3


def _glint(p, k):
    img = Image.new("RGBA", (GLINT_SIZE, GLINT_SIZE), (0, 0, 0, 0))
    px = img.load()
    put = lambda x, y, r: px.__setitem__((GC + x, GC + y), p[r] + (255,))
    if k == 0:
        for i in (1, 2, 3):
            for dx, dy in ((i, 0), (-i, 0), (0, i), (0, -i)):
                put(dx, dy, "light" if i < 3 else "moon")
        put(0, 0, "glow")
    elif k == 1:
        for d in (1, 2):
            for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                put(sx * d if d == 1 else sx, sy * d if d == 1 else sy, "moon")
        put(0, 0, "light")
    else:
        put(0, 0, "light")
    return img


@lru_cache(maxsize=None)
def _glint_cached(p_items):
    p = dict(p_items)
    return [_glint(p, k) for k in range(GLINT_FRAMES)]


def glint_frames(p):
    return _glint_cached(tuple(sorted(p.items())))


def draw_glint(img, p, cx, cy, age):
    """age 0-2: parıltı çizilir; döndürür: çizildi mi."""
    if not 0 <= age < GLINT_FRAMES:
        return False
    f = glint_frames(p)[age]
    img.paste(f, (cx - GC, cy - GC), f)
    return True
