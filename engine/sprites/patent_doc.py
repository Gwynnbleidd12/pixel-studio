"""Pixel belge + mühür. Belgede sadece "PATENT" başlığı, yazı satırı çizgileri ve "2007";
logo yok. Mühür bordo (main2) çift çerçeveli kutu, içinde "PATENT · 2007".

    draw_patent_doc(img, p, x, y)            # 124x112, sol üst (x, y); kutuyu döndürür
    draw_stamp(img, p, cx, cy, age)          # age: mühür hareketinin başından beri kare
Mühür: 0-3. kare büyükten (2x) yerine iner (ease_in), 4. karede vurur (çevresine dither
mürekkep sıçrar, belge 1 px sarsılır: stamp_shake), sonra yerinde kalır.
Mürekkep dokusu: Bayer eşiğiyle birkaç piksel boş bırakılır (gerçek mühür gibi lekeli).
"""
import numpy as np
from PIL import Image, ImageDraw
from ..pixelkit import draw_text, text_width, BAYER4
from .. import easing

DOC_W, DOC_H = 124, 112
STAMP_TEXT = "PATENT · 2007"
LAND = 4


def draw_patent_doc(img, p, x, y):
    d = ImageDraw.Draw(img)
    x1, y1 = x + DOC_W - 1, y + DOC_H - 1
    d.rectangle((x + 2, y + 2, x1 + 2, y1 + 2), fill=p["bg0"])                  # gölge
    d.polygon([(x, y), (x1 - 10, y), (x1, y + 10), (x1, y1), (x, y1)], fill=p["light"], outline=p["bg0"])
    d.polygon([(x1 - 10, y), (x1 - 10, y + 10), (x1, y + 10)], fill=p["moon"], outline=p["bg0"])  # kıvrık köşe
    tw = text_width("PATENT", "title", 16)
    draw_text(img, (x + (DOC_W - tw) // 2, y + 6), "PATENT", p["bg0"], "title", 16)
    d.line((x + 8, y + 26, x1 - 8, y + 26), fill=p["main"])
    for i, ly in enumerate(range(y + 33, y1 - 22, 6)):                         # yazı satırları
        d.line((x + 8, ly, x1 - 8 - (14 if i % 3 == 2 else 0), ly), fill=p["mid"])
    draw_text(img, (x + 8, y1 - 20), "2007", p["bg0"], "title", 16)
    return (x, y, x1 + 2, y1 + 2)


def _stamp_layer(p):
    tw = text_width(STAMP_TEXT, "title", 16)
    w, h = tw + 14, 27
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = p["main2"] + (255,)
    d.rectangle((0, 0, w - 1, h - 1), outline=c)
    d.rectangle((2, 2, w - 3, h - 3), outline=c)
    draw_text(lay, (7, 4), STAMP_TEXT, c, "title", 16)
    a = np.array(lay)
    yy, xx = np.mgrid[0:h, 0:w]
    worn = (BAYER4[(yy * 3) % 4, (xx * 5) % 4] > 0.9) & (xx % 7 == 3)
    a[worn, 3] = 0
    return Image.fromarray(a)


def stamp_shake(age):
    """Vuruş anında belgenin dikey sarsıntısı (px)."""
    return {LAND: 1, LAND + 1: -1}.get(age, 0)


def draw_stamp(img, p, cx, cy, age):
    if age < 0:
        return None
    lay = _stamp_layer(p)
    if age < LAND:
        s = 2.0 - easing.ease_in(age / LAND)
        lay = lay.resize((int(lay.width * s), int(lay.height * s)), Image.NEAREST)
    x, y = int(cx - lay.width // 2), int(cy - lay.height // 2)
    img.paste(lay, (x, y), lay)
    if LAND <= age < LAND + 4:                                                 # mürekkep sıçraması
        d = ImageDraw.Draw(img)
        k = age - LAND
        rng = np.random.default_rng(7)
        for _ in range(14):
            a = rng.uniform(0, 2 * np.pi)
            r = lay.width // 2 + 3 + k * 2 + rng.integers(0, 4)
            px_, py_ = cx + np.cos(a) * r, cy + np.sin(a) * r * 0.45
            if (_ + k) % 3:
                d.point((int(px_), int(py_)), fill=p["main2"])
    return (x, y, x + lay.width - 1, y + lay.height - 1)
