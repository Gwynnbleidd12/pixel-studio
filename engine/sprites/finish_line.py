"""Bitiş çizgisi (yandan kayan yol için): yolun üstünde dama desenli şerit + iki direkte
yanıp sönen dama bayrak (biri arkada, biri önde; sırayla parlar, 2 karede dalgalanır).

    draw_finish_line(img, p, x, road_top, road_bottom, f)
x: şeridin sol kenarı (yol kaydıkça çağıran kod azaltır). f: kare sayacı.
"""
from PIL import ImageDraw

CELL = 3


def _flag(d, p, x, y, wave, lit):
    """8x6 dama bayrak; wave 0/1 bayrağın ucunu 1 px kaydırır. lit: parlak / sönük renkler."""
    on, off = (p["light"], p["bg0"]) if lit else (p["mid"], p["bg1"])
    for j in range(3):
        for i in range(4):
            dy = 1 if (wave and i >= 2) else 0
            col = on if (i + j) % 2 == 0 else off
            d.rectangle((x + i * 2, y + j * 2 + dy, x + i * 2 + 1, y + j * 2 + 1 + dy), fill=col)


def draw_finish_line(img, p, x, road_top, road_bottom, f=0):
    d = ImageDraw.Draw(img)
    x = int(x)
    rows = (road_bottom - road_top) // CELL
    for j in range(rows + 1):                     # yolda dama şerit (iki sütun)
        ox = x
        for i in range(2):
            col = p["light"] if (i + j) % 2 == 0 else p["bg0"]
            y0 = road_top + j * CELL
            d.rectangle((ox + i * CELL, y0, ox + i * CELL + CELL - 1, min(road_bottom, y0 + CELL - 1)), fill=col)
    blink = (f // 8) % 2
    wave = (f // 4) % 2
    for k, (px_, base) in enumerate(((x, road_top), (x + 8, road_bottom))):
        top = base - 26
        d.rectangle((px_ - 1, top - 1, px_ + 1, base), fill=p["bg0"])      # direk konturu
        d.line((px_, top, px_, base), fill=p["moon"])
        d.rectangle((px_ + 1, top - 1, px_ + 9, top + 6), fill=p["bg0"])
        _flag(d, p, px_ + 2, top, wave, lit=(blink == k))
    return (x - 1, road_top - 27, x + 18, road_bottom)
