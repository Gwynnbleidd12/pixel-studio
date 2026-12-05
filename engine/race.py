"""race: yarış videoları için sahne parçaları (stil v2).

  race_scene(img, p, area, scroll, f, speed)   yandan kayan yol, şato siluetleri, büyük dolunay,
                                               amber hız çizgileri (speed 0-1). Şerit bilgisini döndürür.
  minimap(img, p, rect, racers, rubber, f)     yatay pist + yarışçı noktaları + aralarında LASTİK
  big_title(img, p, lines, age, ...)           32'lik büyük başlık: harfler lastik gibi gerilip oturur,
                                               amber parıltılar, 1 kez sarsıntı; silgiyle silinme
  choice_panels(img, p, left, right, rect)     iki büyük yuvarlak panel yan yana
  shake(img, dx, dy)                           bütün kareyi kaydırır (big_title'ın verdiği sarsıntı)

Gerçek bir oyunun pisti, aracı ya da arayüzü değil; kendi tasarımımız.
"""
import math
import random
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw
from .pixelkit import draw_text, text_width, dither_gradient, BAYER4
from .props import stars, moon, castle
from .safe_zone import tracked, MID_BAND
from . import easing, ui_v2

# ---------------------------------------------------------------- YARIŞ SAHNESİ
_CASTLES = [(0, 18, 26, "spire"), (24, 30, 16, "wall"), (60, 12, 34, "spire"), (78, 26, 20, "wall"),
            (112, 16, 28, "spire"), (138, 34, 14, "wall"), (180, 14, 38, "spire"), (200, 24, 18, "wall"),
            (232, 18, 24, "spire")]
CASTLE_PERIOD = 270


@lru_cache(maxsize=8)
def _sky(p_items, w, h, horizon, moon_xy, moon_r):
    """Gökyüzü katmanı (dither geçiş + yıldızlar + ay): her karede aynı, bir kez çizilir."""
    p = dict(p_items)
    lay = Image.new("RGB", (w, h), p["bg0"])
    dither_gradient(lay, (0, 0, w, horizon), p["bg0"], p["bg2"])
    stars(lay, p, seed=11, n=w * horizon // 300, area=(0, 0, w, horizon - 20))
    moon(lay, p, moon_xy[0], moon_xy[1], moon_r)
    return lay


def race_scene(img, p, area, scroll=0, f=0, speed=0.0, moon_xy=(196, 30), moon_r=22, road_h=36):
    """area = (x0, y0, x1, y1) içinde çizer (dışına taşmaz). scroll: yolun kayması (px).
    Katmanlar farklı hızda kayar (parallax): ay 0, şatolar 0.25, yol 1.
    Döndürür: {"road_top", "road_bottom", "lanes": [arka şerit tabanı, ön şerit tabanı]} (mutlak y).
    Kartı şeride koymak: y = lane - 31 (kart 32 px, tekerlek altı 30. satır)."""
    x0, y0, x1, y1 = area
    w, h = x1 - x0 + 1, y1 - y0 + 1
    horizon = h - road_h
    lay = _sky(tuple(sorted(p.items())), w, h, horizon, tuple(moon_xy), moon_r).copy()
    cs = int(scroll * 0.25) % CASTLE_PERIOD
    for rep in (0, CASTLE_PERIOD):
        castle(lay, p, horizon, [(cx - cs + rep, cw, ch, k) for cx, cw, ch, k in _CASTLES], seed=3, t=f / 30)
    d = ImageDraw.Draw(lay)
    d.rectangle((0, horizon, w, h), fill=p["bg1"])                       # asfalt
    s = int(scroll) % 12
    for x in range(-s, w, 12):                                            # bordür: kayan iki renk
        d.rectangle((x, horizon, x + 5, horizon + 1), fill=p["mid"])
        d.rectangle((x + 6, horizon, x + 11, horizon + 1), fill=p["light"])
    mid_y = horizon + road_h // 2
    s2 = int(scroll) % 20
    for x in range(-s2, w, 20):                                           # orta şerit çizgisi
        d.rectangle((x, mid_y, x + 9, mid_y), fill=p["moon"])
    d.line((0, h - 1, w, h - 1), fill=p["mid"])
    if speed > 0:                                                         # amber hız çizgileri
        rnd = random.Random(5)
        n = int(18 * speed)
        for i in range(n):
            ly = rnd.randrange(4, h - 3)
            ln = rnd.randrange(8, 22)
            v = rnd.uniform(6, 11) * (0.5 + speed)
            lx = int((rnd.randrange(0, w + 40) - f * v) % (w + 40)) - 20
            col = p["accent"] if i % 3 else p["glow"]
            d.line((lx, ly, lx + int(ln * (0.6 + speed * 0.6)), ly), fill=col)
    img.paste(lay, (x0, y0))
    return {"road_top": y0 + horizon, "road_bottom": y1,
            "lanes": [y0 + horizon + 14, y0 + h - 4]}


# ---------------------------------------------------------------- MİNİ HARİTA
DOT = {"player": "glow", "bat": "main", "ghost": "moon", "rival": "mid"}


def _rubber(img, p, xa, xb, y, tension, f):
    """Lastik: gevşekken amber ve dalgalı, gerildikçe düzleşir ve bordoya döner,
    1'e yakınken 1 px titrer. Renk geçişi dither: gerginlik kadar piksel bordo."""
    t = easing.clamp01(tension)
    amp = 4.0 * (1 - t) ** 1.5
    jit = (1 if f % 2 else -1) if t > 0.85 else 0
    lo, hi = sorted((int(xa), int(xb)))
    px = img.load()
    W, H = img.size
    L = max(1, hi - lo)
    for x in range(lo, hi + 1):
        u = (x - lo) / L
        yy = y + jit + int(round(amp * math.sin(u * math.pi * 3 + f * 0.35) * math.sin(u * math.pi)))
        col = p["main2"] if BAYER4[yy % 4, x % 4] < t else p["accent"]
        for dy in (0, 1):
            if 0 <= x < W and 0 <= yy + dy < H:
                px[x, yy + dy] = col


@tracked("minimap")
def minimap(img, p, rect, racers, rubber=None, f=0):
    """Mini harita. rect = (x0, y0, x1, y1); pist çizgisi alttan 7 px yukarıda.
    racers: [{"pos": 0-1, "kind": "player"|"bat"|"ghost"|"rival", "label": str|None,
              "frame": bool (amber çerçeve), "label_dy": int}]
    rubber: {"a": i, "b": j, "tension": 0-1} (yarışçı sırası) ya da None.
    Etiketler noktaların üstünde hap içinde. Hepsi tek kayıt ('minimap'): 3 öğe kuralında
    tek öğe sayılır."""
    x0, y0, x1, y1 = rect
    ty = y1 - 7
    d = ImageDraw.Draw(img)
    d.line((x0 + 4, ty, x1 - 4, ty), fill=p["mid"])
    for tx in (x0 + 4, x1 - 4):
        d.line((tx, ty - 3, tx, ty + 3), fill=p["moon"])
    for cx in range(x1 - 4, x1 - 1):                                     # bitiş: minik dama
        for cy in range(ty - 3, ty + 4):
            d.point((cx, cy), fill=p["light"] if (cx + cy) % 2 else p["bg0"])
    xs = [int(round(x0 + 6 + r["pos"] * (x1 - x0 - 14))) for r in racers]
    if rubber:
        _rubber(img, p, xs[rubber["a"]], xs[rubber["b"]], ty - 1, rubber["tension"], f)
    for r, x in zip(racers, xs):
        col = p[DOT.get(r["kind"], "mid")]
        big = r["kind"] == "player"
        rr = 3 if big else 2
        d.ellipse((x - rr - 1, ty - rr - 1, x + rr + 1, ty + rr + 1), fill=p["bg0"])
        d.ellipse((x - rr, ty - rr, x + rr, ty + rr), fill=col)
        if r.get("frame"):
            d.rectangle((x - 6, ty - 6, x + 6, ty + 6), outline=p["accent"])
        if r.get("label"):
            lw = text_width(r["label"], "title", 16) + 14
            lx = max(x0, min(x1 - lw + 1, x - lw // 2))
            ly = ty - 30 + r.get("label_dy", 0)
            d.line((x, ly + 21, x, ty - rr - 2), fill=p["moon"])
            ui_v2.pill_chip(img, p, lx, ly, r["label"], "light", "bg0", "moon", pad=4)
    return rect


# ---------------------------------------------------------------- BÜYÜK BAŞLIK
LETTER_STEP = 2          # harfler arası gecikme (kare)
LETTER_FRAMES = 9        # bir harfin gerilip oturması
LINE_H = 38
ERASE_FRAMES = 18


def _glyph(p, ch):
    w = max(4, text_width(ch, "title", 32))
    g = Image.new("RGBA", (w + 4, 44), (0, 0, 0, 0))
    draw_text(g, (2, 0), ch, p["light"] + (255,), "title", 32, outline=p["bg0"] + (255,), shadow=p["main"] + (255,))
    return g


def _layout(lines, area):
    x0, y0, x1, y1 = area
    total = len(lines) * LINE_H
    top = y0 + (y1 - y0 + 1 - total) // 2
    out = []
    for li, line in enumerate(lines):
        lw = text_width(line, "title", 32)
        x = x0 + (x1 - x0 + 1 - lw) // 2
        for ch in line:
            out.append((ch, x, top + li * LINE_H, li))
            x += text_width(ch, "title", 32)
    return out


def title_len(lines):
    """Bütün harflerin oturması için gereken kare."""
    n = sum(len(l.replace(" ", "")) for l in lines)
    return (n - 1) * LETTER_STEP + LETTER_FRAMES


def title_shake(lines, age):
    """Son harf oturunca 4 karelik hafif sarsıntı: (dx, dy)."""
    k = age - title_len(lines)
    return {0: (2, 1), 1: (-2, -1), 2: (1, 0), 3: (-1, 0)}.get(k, (0, 0))


def shake(img, dx, dy):
    """Bütün kareyi (dx, dy) kaydırır; kenarda açılan şerit kenar pikselleriyle dolar."""
    if not dx and not dy:
        return img
    a = np.array(img)
    a = np.roll(a, (dy, dx), axis=(0, 1))
    if dy > 0: a[:dy] = a[dy]
    if dy < 0: a[dy:] = a[dy - 1]
    if dx > 0: a[:, :dx] = a[:, dx:dx + 1]
    if dx < 0: a[:, dx:] = a[:, dx - 1:dx]
    img.paste(Image.fromarray(a))
    return img


def _sparkle(d, p, x, y, k):
    """4 kollu küçük parıltı: k 0-3 boyut adımı."""
    col = p["glow"] if k % 2 else p["accent"]
    r = (1, 2, 3, 1)[k % 4]
    d.line((x - r, y, x + r, y), fill=col)
    d.line((x, y - r, x, y + r), fill=col)


def _letters(img, p, lines, age, area, keep=None):
    """Harfleri çizer. keep(x) False dönen harf atlanır (silgi)."""
    i = 0
    glyphs = []
    for ch, x, y, li in _layout(lines, area):
        if ch == " ":
            continue
        a = age - i * LETTER_STEP
        i += 1
        if a < 0 or (keep and not keep(x)):
            continue
        k = easing.clamp01((a + 1) / LETTER_FRAMES)
        e = easing.ease_out_back(k, 1.6)
        sy = 1 + 0.9 * (1 - e)                       # başta uzun ve ince, sonra ezilip oturur
        sx = 1 / math.sqrt(max(0.35, sy))
        g = _glyph(p, ch)
        if k < 1:
            g = g.resize((max(1, round(g.width * sx)), max(1, round(g.height * sy))), Image.NEAREST)
        gx = x - 2 + (round(text_width(ch, "title", 32) * (1 - sx)) // 2 if k < 1 else 0)
        gy = y + 44 - g.height - (round(10 * (1 - min(1, e))) if k < 1 else 0)
        img.paste(g, (gx, gy), g)
        glyphs.append((x, y, a))
    return glyphs


@tracked("big_title")
def big_title(img, p, lines, age, area=None, erase_age=None, then=None):
    """Orta bantta 32'lik büyük başlık. age: başlığın başından beri kare.
    erase_age verilirse silgi soldan sağa geçer (ERASE_FRAMES kare), geçtiği harfler silinir,
    yerine kırıntılar düşer; silgi bitince 'then' satırları aynı animasyonla gelir.
    Döndürür: {"shake": (dx, dy)} -> çağıran kod kare sonunda shake(img, dx, dy) uygular."""
    area = area or (MID_BAND[0], MID_BAND[1], MID_BAND[2], MID_BAND[3])
    if age < 0:
        return {"shake": (0, 0)}
    d = ImageDraw.Draw(img)
    if erase_age is None or erase_age < 0:
        glyphs = _letters(img, p, lines, age, area)
        for gx, gy, a in glyphs:                    # parıltılar: harf oturduktan sonra kısa süre
            s = a - LETTER_FRAMES + 2
            if 0 <= s < 12:
                rnd = random.Random(gx * 7 + gy)
                _sparkle(d, p, gx + rnd.randrange(-4, 20), gy + rnd.randrange(0, 34), s // 3)
        return {"shake": title_shake(lines, age)}
    lay = _layout(lines, area)
    xs = [x for ch, x, y, li in lay]
    lo, hi = min(xs) - 6, max(xs) + 26
    ex = lo + int((hi - lo) * easing.ease_in_out(erase_age / ERASE_FRAMES))
    if erase_age < ERASE_FRAMES:
        _letters(img, p, lines, age, area, keep=lambda x: x > ex)
        rnd = random.Random(erase_age)
        top = min(y for ch, x, y, li in lay)
        bottom = max(y for ch, x, y, li in lay) + 40
        for _ in range(10):                          # kırıntılar
            cx = rnd.randrange(lo, max(lo + 1, ex))
            cy = rnd.randrange(top + 10, bottom)
            d.point((cx, cy), fill=p["mid"] if _ % 2 else p["light"])
        bob = (erase_age % 4) // 2                   # silgi: kemik gövde + bordo kılıf, sürtünürken iner kalkar
        for ly in sorted({y for ch, x, y, li in lay}):
            d.rectangle((ex - 1, ly + 7 + bob, ex + 23, ly + 30 + bob), fill=p["bg0"])
            d.rectangle((ex, ly + 8 + bob, ex + 22, ly + 29 + bob), fill=p["light"])
            d.rectangle((ex + 10, ly + 8 + bob, ex + 22, ly + 29 + bob), fill=p["main2"])
            d.line((ex + 10, ly + 8 + bob, ex + 10, ly + 29 + bob), fill=p["bg0"])
        return {"shake": (0, 0)}
    if then:
        a2 = erase_age - ERASE_FRAMES
        _letters(img, p, then, a2, area)
        return {"shake": title_shake(then, a2)}
    return {"shake": (0, 0)}


# ---------------------------------------------------------------- SEÇİM PANELLERİ
@tracked("choice_panels")
def choice_panels(img, p, left, right, rect=None, gap=34, roles=("moon", "main2")):
    """İki büyük yuvarlak panel yan yana, ortada 'gap' px boşluk (maskot için).
    Yazılar 32 boyutunda. İki panel tek öğe sayılır. Kutuları döndürür."""
    x0, y0, x1, y1 = rect or (MID_BAND[0], MID_BAND[1] + 30, MID_BAND[2] - 1, MID_BAND[1] + 100)
    w = (x1 - x0 + 1 - gap) // 2
    boxes = []
    for i, (text, role) in enumerate(((left, roles[0]), (right, roles[1]))):
        bx = x0 + i * (w + gap)
        box = (bx, y0, bx + w - 1, y1)
        ui_v2.rounded_panel(img, p, box, 4, "night", role)
        tw = text_width(text, "title", 32)
        draw_text(img, (bx + (w - tw) // 2, y0 + (y1 - y0 + 1 - 36) // 2), text, p["light"], "title", 32,
                  outline=p["bg0"], shadow=p[role])
        boxes.append(box)
    return boxes
