"""Şato suru tile seti (16x16): sur taşı, mazgal, zemin.

TILE NEDİR? Oyun dünyası küçük kare parçalardan (tile) döşenir; aynı 16x16 parça yan yana
ve alt alta tekrarlanır. Bunun işe yaraması için tile'ın kenarları DİKİŞSİZ olmalı: sağ
kenar sol kenarla, alt kenar üst kenarla devam etmeli. Burada taş sıraları 4 px yüksek
(3 taş + 1 harç) ve taşlar 8 px geniş; 16 hem 4'e hem 8'e bölündüğü için desen her
yönde kesintisiz tekrar eder.

  wall   : sur taşı, düz duvar dolgusu
  crenel : mazgal; 10 px dolu diş (merlon) + 6 px boşluk (üstte şeffaf)
  floor  : zemin; ay ışığı vuran kapak taşları + altında duvar
Hepsi palet rolleriyle; ay ışığı kenarı 'moon', sıcak taşlar 'brown'.
"""
from functools import lru_cache
from PIL import Image, ImageDraw

T = 16           # tile boyutu
ROW_H = 4        # taş sırası yüksekliği (3 taş + 1 harç)
BRICK_W = 8

# Taş tonları: (sıra, sütun) -> rol. Elle seçildi ki tekrar desenine 'rastgele' doku versin.
_STONE = [["bg2", "mid"], ["bg2", "bg2"], ["mid", "bg2"], ["bg2", "brown"]]
_LIGHTER = {"bg2": "mid", "mid": "brown", "brown": "mid"}


def _bricks(img, p, y0=0, y1=T, dark=False):
    """y0..y1 satırları arasına harçlı taş deseni çizer (dikişsiz)."""
    d = ImageDraw.Draw(img)
    for r in range((y1 - y0) // ROW_H):
        y = y0 + r * ROW_H
        d.line((0, y, T - 1, y), fill=p["bg0"])                    # yatay harç
        off = ((y // ROW_H) % 2) * (BRICK_W // 2)                  # her sıra yarım taş kayık (mutlak sıraya göre: tile'lar alt alta da dikişsiz)
        for c in range(-1, T // BRICK_W + 1):
            x = c * BRICK_W + off
            role = _STONE[(y // ROW_H) % 4][c % 2]
            if dark:
                role = "bg1" if role == "bg2" else "bg2"
            a, b = max(0, x + 1), min(T - 1, x + BRICK_W - 1)
            if a > b:
                continue
            d.rectangle((a, y + 1, b, y + ROW_H - 1), fill=p[role])
            d.line((a, y + 1, b, y + 1), fill=p[_LIGHTER.get(role, role)] if not dark else p[role])
            d.line((a, y + ROW_H - 1, b, y + ROW_H - 1), fill=p["bg1"])  # alt gölge
            if 0 <= x < T:
                d.line((x, y + 1, x, y + ROW_H - 1), fill=p["bg0"])  # dikey harç


def wall(p):
    img = Image.new("RGBA", (T, T), p["bg0"] + (255,))
    _bricks(img, p)
    return img


def crenel(p):
    """Mazgal: soldaki 10 px dolu diş, sağdaki 6 px boşluk (üst 6 satır şeffaf).
    Oyuncunun ARKASINDA durur; bu yüzden taşları koyu tonda, karakter önde parlasın.
    Sadece dişin kapak taşına ay ışığı vurur."""
    img = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    body = Image.new("RGBA", (T, T), p["bg0"] + (255,))
    _bricks(body, p, dark=True)
    img.paste(body, (0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 0, T - 1, 5), fill=(0, 0, 0, 0))              # boşluk (gediği)
    d.rectangle((0, 0, 9, 1), fill=p["mid"])                       # dişin kapak taşı
    d.line((0, 0, 9, 0), fill=p["moon"])                           # ay ışığı
    d.line((9, 0, 9, 5), fill=p["bg0"])                            # dişin sağ kenarı (gölge)
    d.line((10, 6, T - 1, 6), fill=p["mid"])                       # gedik tabanı
    return img


def floor(p):
    """Zemin: üstte ay ışığı alan kapak taşları (oyuncu burada durur), altında kapağın
    gölgesinde kalan koyu bir sıra, sonra normal sur taşı (altına wall tile'ı dikişsiz oturur)."""
    img = Image.new("RGBA", (T, T), p["bg0"] + (255,))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, T - 1, 2), fill=p["mid"])
    for x in range(0, T, 2):                                       # kenarda dither'lı ay ışığı
        d.point((x, 0), fill=p["moon"])
    d.point((3, 1), fill=p["brown"]); d.point((11, 2), fill=p["bg2"])
    for x in (5, 13):                                              # kapak taşı ekleri
        d.line((x, 0, x, 2), fill=p["bg0"])
    d.line((0, 3, T - 1, 3), fill=p["bg0"])                        # kapağın gölgesi
    _bricks(img, p, 4, 8, dark=True)
    _bricks(img, p, 8, T)
    return img


@lru_cache(maxsize=None)
def _cached(p_items):
    p = dict(p_items)
    return {"wall": wall(p), "crenel": crenel(p), "floor": floor(p)}


def rampart_tiles(p):
    """{"wall", "crenel", "floor"} -> 16x16 RGBA."""
    return _cached(tuple(sorted(p.items())))


def draw_rampart(img, p, ground_y, x0=0, x1=None, parapet=True, scroll=0):
    """Sur döşer: ground_y oyuncunun bastığı satır (zemin tile'ının üst kenarı).
    parapet: zeminin hemen üstüne arka plan mazgalları. scroll: yatay kaydırma (px),
    koşan kamera için; tile'lar dikişsiz olduğu için her değerde düzgün görünür."""
    t = rampart_tiles(p)
    W, H = img.size
    x1 = W if x1 is None else x1
    start = x0 - (scroll % T)
    for x in range(start, x1, T):
        if parapet:
            img.paste(t["crenel"], (x, ground_y - T), t["crenel"])
        img.paste(t["floor"], (x, ground_y), t["floor"])
        for y in range(ground_y + T, H, T):
            img.paste(t["wall"], (x, y), t["wall"])
