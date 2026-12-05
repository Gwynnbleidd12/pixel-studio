"""Eşya ikonları (12x12, kendi tasarımımız): çakıl (zayıf) ve roket (güçlü).
Sivri uçlar 1 px körleştirilmiş (stil v2, B5).

    draw_item(img, p, "pebble" | "rocket", x, y, i=0)   # roketin alevi 2 karede titrer
"""
from functools import lru_cache
from .grid import from_rows, outline

PEBBLE = [
    "............",
    "............",
    "............",
    "............",
    "....DDDD....",
    "..DDlDDDDD..",
    ".DlDDDDDDwD.",
    ".DDDDDDDwwD.",
    ".DDDDDDwwww.",
    "..DwwwwwwD..",
    "............",
    "............",
]

ROCKET = [  # sağa bakar: bordo burun (küt), kemik gövde, ay rengi pencere, bordo kanatlar
    "............",
    "...MM.......",
    "...MMM......",
    "..llllllll..",
    ".EllNNllllRR",
    "GEllNNllllRR",
    ".EllllllllR.",
    "..llllllll..",
    "...MMM......",
    "...MM.......",
    "............",
    "............",
]
ROCKET_FLAME2 = {4: ".GllNNllllRR", 5: "EEllNNllllRR", 6: "GEllllllllR."}


@lru_cache(maxsize=None)
def _cached(p_items):
    p = dict(p_items)
    rk2 = [ROCKET_FLAME2.get(i, r) for i, r in enumerate(ROCKET)]
    mk = lambda rows: outline(from_rows(rows, p), p["bg0"])
    return {"pebble": [mk(PEBBLE)], "rocket": [mk(ROCKET), mk(rk2)]}


def item_frames(p):
    return _cached(tuple(sorted(p.items())))


def draw_item(img, p, kind, x, y, i=0):
    seq = item_frames(p)[kind]
    f = seq[i % len(seq)]
    img.paste(f, (int(x), int(y)), f)
