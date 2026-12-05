"""Sandık: 16x16, kapalı + 3 karelik açılma (kapak aralanır, kalkar, arkaya yatar; içi parlar).

    f = chest_frames(p)[k]        # k: 0 kapalı, 1-3 açılma
    draw_chest(img, p, x, y, k)
Gövde kahverengi (brown), demir bantlar 'mid', kilit amber, iç ışık 'glow'.
"""
from functools import lru_cache
from .grid import from_rows, outline

W, H = 16, 16

_BODY = [
    ".DDDDDDEEDDDDDD.",
    ".wDwwwwEEwwwwDw.",
    ".wDwwwwwwwwwwDw.",
    ".wDwwwwwwwwwwDw.",
    ".wDwwwwwwwwwwDw.",
    ".DDDDDDDDDDDDDD.",
]
_LID = [
    "..wwwwwwwwwwww..",
    ".wDwwwwwwwwwwDw.",
    ".wDwwwwwwwwwwDw.",
]
EMPTY = "................"

FRAMES = [
    # 0: kapalı
    [EMPTY] * 7 + _LID + _BODY,
    # 1: kapak 1 px aralık, aradan ışık sızar
    [EMPTY] * 6 + _LID + ["..GGGGGGGGGGGG.."] + _BODY,
    # 2: kapak kalkmış (yandan ince görünür), içi parlıyor
    [EMPTY] * 3 + ["..wwwwwwwwwwww..",
                   ".wDDDDDDDDDDDDw.",
                   "..G..G...G..G...",
                   "...GG.lGGl.GG...",
                   "..GGGGGlGGGGGG..",
                   ".BGGGGGGGGGGGGB."] + _BODY[:1] + _BODY[1:],
    # 3: kapak arkaya yatmış, ışık yukarı taşar
    ["......G.........",
     "..G.......G...G.",
     ".wwwwwwwwwwwwww.",
     ".wDwwwwwwwwwwDw.",
     "....G...lG......",
     "..G.GG.GllG.G...",
     "...GGGGGlGGGG...",
     ".BGGGGGGGGGGGGB.",
     ".BGGGGGGGGGGGGB.",
     "................"] + _BODY,
]


@lru_cache(maxsize=None)
def _cached(p_items):
    p = dict(p_items)
    out = []
    for rows in FRAMES:
        rows = (rows + [EMPTY] * H)[:H]
        out.append(outline(from_rows(rows, p, (W, H + 1)), p["bg0"]))
    return out


def chest_frames(p):
    return _cached(tuple(sorted(p.items())))


def draw_chest(img, p, x, y, k=0):
    f = chest_frames(p)[max(0, min(3, k))]
    img.paste(f, (int(x), int(y)), f)
