"""Yarasa düşman: 16x10, kanat çırpma 3 kare + dalış pozu.

Renkler: gövde ve kulaklar 'mid', kanat zarı 'main' (gölgesi 'main_dk'), gözler 'main2'
(maskotun amber gözünden ayrılsın: düşman = kırmızı), dişler 'fang'. Kontur bg0.
Kanat kareleri 1-2-3-2 sırasıyla döndürülünce akıcı çırpma olur (FLAP_CYCLE).

    f = bat_frames(p)["flap"][FLAP_CYCLE[i % 4]]
"""
from functools import lru_cache
from PIL import Image
from .grid import from_rows, outline, flip

W, H = 16, 10
FLAP_CYCLE = (0, 1, 2, 1)   # yukarı, orta, aşağı, orta

FLAP = [
    ["................",
     ".M............M.",
     ".MM..........MM.",
     "..MM..D..D..MM..",
     "..mMM.DDDD.MMm..",
     "...mmMDRRDMmm...",
     "......DDDD......",
     ".......FF.......",
     "................",
     "................"],
    ["................",
     "................",
     "................",
     "......D..D......",
     ".MMMM.DDDD.MMMM.",
     ".mmmMMDRRDMMmmm.",
     "..m.mmDDDDmm.m..",
     ".......FF.......",
     "................",
     "................"],
    ["................",
     "................",
     "................",
     "......D..D......",
     "....MMDDDDMM....",
     "...MMmDRRDmMM...",
     "..MMm.DDDD.mMM..",
     ".MMm...FF...mMM.",
     ".Mm..........mM.",
     "................"],
]

DIVE = [
    "................",
    "...M........M...",
    "...MM......MM...",
    "....MM.DD.MM....",
    ".....mMDDMm.....",
    "......DDDD......",
    "......DRRD......",
    "......DDDD......",
    ".......FF.......",
    "................",
]


@lru_cache(maxsize=None)
def _frames_cached(p_items, facing):
    p = dict(p_items)
    mk = lambda rows: outline(from_rows(rows, p, (W, H)), p["bg0"])
    out = {"flap": [mk(r) for r in FLAP], "dive": [mk(DIVE)]}
    if facing == "left":
        out = {k: [flip(f) for f in v] for k, v in out.items()}
    return out


def bat_frames(p, facing="right"):
    """{"flap": [3 kare], "dive": [1 kare]} RGBA görüntüleri."""
    return _frames_cached(tuple(sorted(p.items())), facing)


def draw_bat(img, p, x, y, i=0, dive=False):
    """(x, y) sol üst köşe. i: kare sayacı (FLAP_CYCLE ile döner)."""
    fr = bat_frames(p)
    f = fr["dive"][0] if dive else fr["flap"][FLAP_CYCLE[i % len(FLAP_CYCLE)]]
    img.paste(f, (x, y), f)
