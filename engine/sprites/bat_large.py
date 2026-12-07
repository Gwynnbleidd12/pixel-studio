"""Büyük yarasa düşman: 24x14, kanat çırpma 3 kare + dalış pozu (video 004, şövalyenin karşısı).

engine/sprites/bat.py'deki 16x10 yarasa değişmez; bu ayrı bir sprite. Oyun 2x ölçeğinde
22x44'lük şövalyenin yanında okunsun diye büyütüldü (eski yarasayı 2 kat büyütmek piksel
boyutlarını karıştırırdı, bu yüzden yeniden çizildi).

Renkler (eskisiyle aynı roller): gövde ve kulaklar 'mid', kanat zarı 'main' (parmak
kemikleri ve gölge 'main_dk'), gözler 'main2', dişler 'fang'. Kontur bg0.
Gövde bütün karelerde aynı satırlarda (kulak 2, göz 4, diş 5): hitbox sabit kalır,
yalnızca kanatlar değişir. Kanat kareleri 0-1-2-1 sırasıyla döner (FLAP_CYCLE).

    f = bat_large_frames(p)["flap"][FLAP_CYCLE[i % 4]]
"""
from functools import lru_cache
from .grid import from_rows, outline, flip

W, H = 24, 14
FLAP_CYCLE = (0, 1, 2, 1)   # yukarı, orta, aşağı, orta
HITBOX = (8, 2, 15, 10)     # gövde kutusu (sprite içinde, x0 y0 x1 y1), kanatlar hariç

FLAP = [
    # 0: kanatlar yukarıda
    ["M......................M",
     "MM....................MM",
     ".MM.......D..D.......MM.",
     ".MmM......DDDD......MmM.",
     "..MmM....DRDDRD....MmM..",
     "..MmmMM..DDFFDD..MMmmM..",
     "...MmmMMMDDDDDDMMMmmM...",
     "....m.mmmMDDDDMmmm.m....",
     "..........DDDD..........",
     "...........DD...........",
     "........................",
     "........................",
     "........................",
     "........................"],
    # 1: kanatlar yatay
    ["........................",
     "........................",
     "..........D..D..........",
     "..........DDDD..........",
     "..MMMM...DRDDRD...MMMM..",
     ".MMMMMMM.DDFFDD.MMMMMMM.",
     "MMmmMMmmMDDDDDDMmmMMmmMM",
     "Mm..mm..mmDDDDmm..mm..mM",
     "m.........DDDD.........m",
     "...........DD...........",
     "........................",
     "........................",
     "........................",
     "........................"],
    # 2: kanatlar aşağıda
    ["........................",
     "........................",
     "..........D..D..........",
     "..........DDDD..........",
     ".........DRDDRD.........",
     ".......MMDDFFDDMM.......",
     ".....MMMMDDDDDDMMMM.....",
     "...MMMMmmMDDDDMmmMMMM...",
     "..MMMmm..mDDDDm..mmMMM..",
     ".MMmm......DD......mmMM.",
     ".Mm..................mM.",
     ".m....................m.",
     "........................",
     "........................"],
]

DIVE = [
    "........................",
    "...M................M...",
    "...MM.....D..D.....MM...",
    "....MM....DDDD....MM....",
    ".....MM..DRDDRD..MM.....",
    "......mM.DDFFDD.Mm......",
    ".......mMDDDDDDMm.......",
    "........mmDDDDmm........",
    "..........DDDD..........",
    "...........DD...........",
    "........................",
    "........................",
    "........................",
    "........................",
]


@lru_cache(maxsize=None)
def _frames_cached(p_items, facing):
    p = dict(p_items)
    mk = lambda rows: outline(from_rows(rows, p, (W, H)), p["bg0"])
    out = {"flap": [mk(r) for r in FLAP], "dive": [mk(DIVE)]}
    if facing == "left":
        out = {k: [flip(f) for f in v] for k, v in out.items()}
    return out


def bat_large_frames(p, facing="right"):
    """{"flap": [3 kare], "dive": [1 kare]} RGBA görüntüleri."""
    return _frames_cached(tuple(sorted(p.items())), facing)


def draw_bat_large(img, p, x, y, i=0, dive=False):
    """(x, y) sol üst köşe. i: kare sayacı (FLAP_CYCLE ile döner)."""
    fr = bat_large_frames(p)
    f = fr["dive"][0] if dive else fr["flap"][FLAP_CYCLE[i % len(FLAP_CYCLE)]]
    img.paste(f, (x, y), f)
