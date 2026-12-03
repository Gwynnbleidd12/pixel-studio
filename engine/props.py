"""Sahnelerde tekrar kullanılan pixel objeler. Hepsi paletteki rol isimleriyle boyanır."""
from .pixelkit import *
import random

def stars(img, p, seed=1, n=60, area=None, t=0.0):
    W, H = img.size
    x0, y0, x1, y1 = area or (0, 0, W, H)
    rnd = random.Random(seed)
    px = img.load()
    for i in range(n):
        x, y = rnd.randrange(x0, x1), rnd.randrange(y0, y1)
        tw = math.sin(t * 3 + i * 1.7)  # yanıp sönme
        col = p["light"] if tw > 0.6 else (p["mid"] if tw > -0.3 else p["bg2"])
        px[x, y] = col

def skyline(img, p, base_y, seed=7, t=0.0, lit=1.0, far=True):
    """Genel bir gece şehri siluyeti (belirli bir oyunun haritası değil)."""
    W, H = img.size
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img)
    if far:  # arka sıra: daha koyu, daha alçak
        x = 0
        while x < W:
            w, h = rnd.randint(10, 22), rnd.randint(25, 70)
            d.rectangle((x, base_y - h, x + w, H), fill=p["bg2"])
            x += w + rnd.randint(0, 3)
    x = -4
    rnd2 = random.Random(seed + 99)
    while x < W:
        w, h = rnd2.randint(14, 30), rnd2.randint(40, 120)
        top = base_y - h
        d.rectangle((x, top, x + w, H), fill=p["bg1"])
        d.line((x, top, x + w, top), fill=p["mid"])  # çatı kenarı
        if rnd2.random() < 0.3:  # anten
            ax = x + w // 2
            d.line((ax, top - 8, ax, top), fill=p["mid"])
            if math.sin(t * 4 + x) > 0:
                d.point((ax, top - 9), fill=p["main2"])
        # pencereler
        for wy in range(top + 4, H - 4, 5):
            for wx in range(x + 3, x + w - 2, 4):
                r = rnd2.random()
                if r < 0.33 * lit:
                    flick = math.sin(t * 2 + wx * 0.7 + wy) > -0.95
                    d.rectangle((wx, wy, wx + 1, wy + 1),
                                fill=p["accent"] if (r < 0.08 and flick) else p["brown"])
        x += w + rnd2.randint(1, 4)

def moon(img, p, cx, cy, r, body="light", crater="glow", halo="bg2"):
    """body/crater/halo palet rolüdür; soğuk gece sahnelerinde body="moon" verilebilir."""
    dither_circle(img, cx, cy, r * 2.2, p[halo], density=0.9)  # hale
    d = ImageDraw.Draw(img)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=p[body])
    d.ellipse((cx - r * 0.35, cy - r * 0.5, cx - r * 0.05, cy - r * 0.2), fill=p[crater])
    d.ellipse((cx + r * 0.2, cy + r * 0.1, cx + r * 0.5, cy + r * 0.4), fill=p[crater])

def ball(img, p, x, y, r=2):
    d = ImageDraw.Draw(img)
    d.ellipse((x - r, y - r, x + r, y + r), fill=p["light"])
    d.point((x - r // 2, y - r // 2), fill=p["glow"])

def ping_pong_table(img, p, cx, top_y, w=150, depth=34, tilt=26):
    """Hafif perspektifli masa: üst yüzey yamuk, ortada file."""
    d = ImageDraw.Draw(img)
    half_far, half_near = (w - tilt) // 2, w // 2
    far_y, near_y = top_y, top_y + depth
    poly = [(cx - half_far, far_y), (cx + half_far, far_y),
            (cx + half_near, near_y), (cx - half_near, near_y)]
    d.polygon(poly, fill=p["main"])
    # kenar çizgileri
    d.line(poly + [poly[0]], fill=p["light"])
    d.line((cx, far_y, cx, near_y), fill=p["light"])  # orta çizgi (uzunlamasına)
    # ön kalınlık + ayaklar
    d.rectangle((cx - half_near, near_y + 1, cx + half_near, near_y + 3), fill=p["bg2"])
    for lx in (cx - half_near + 8, cx + half_near - 8):
        d.rectangle((lx - 1, near_y + 4, lx + 1, near_y + 30), fill=p["bg2"])
    # file (masanın ortasından yana doğru)
    net_y0 = far_y + depth // 2
    d.rectangle((cx - (half_far + half_near) // 2 - 2, net_y0 - 6,
                 cx + (half_far + half_near) // 2 + 2, net_y0), fill=None, outline=p["mid"])
    for nx in range(cx - (half_far + half_near) // 2, cx + (half_far + half_near) // 2, 3):
        d.line((nx, net_y0 - 6, nx, net_y0), fill=p["mid"])
    d.line((cx - (half_far + half_near) // 2 - 2, net_y0 - 6,
            cx + (half_far + half_near) // 2 + 2, net_y0 - 6), fill=p["light"])
    return far_y, near_y

def paddle(img, p, x, y, flip=False, swing=0.0, s=1):
    d = ImageDraw.Draw(img)
    off = int(swing * 4 * s) * (-1 if flip else 1)
    box = (x - 6 * s + off, y - 7 * s, x + 6 * s + off, y + 5 * s)
    d.ellipse(box, fill=p["main2"], outline=p["bg0"])
    d.rectangle((x - s + off, y + 5 * s, x + s + off, y + 12 * s), fill=p["brown"])

def crt(img, p, box, on=1.0, t=0.0, screen_fill=None):
    """Eski tüplü monitör çerçevesi. on: 0->1 açılma animasyonu. Ekran kutusunu döndürür."""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, y0, x1, y1), radius=6, fill=p["mid"], outline=p["bg0"])
    d.rounded_rectangle((x0 + 2, y0 + 2, x1 - 2, y1 - 2), radius=5, outline=p["brown"])
    # ayak
    mx = (x0 + x1) // 2
    d.rectangle((mx - 14, y1, mx + 14, y1 + 5), fill=p["brown"])
    d.rectangle((mx - 22, y1 + 5, mx + 22, y1 + 8), fill=p["mid"])
    # düğme + led
    d.rectangle((x1 - 14, y1 - 8, x1 - 8, y1 - 5), fill=p["bg1"])
    d.point((x1 - 20, y1 - 7), fill=p["main2"] if on > 0 else p["bg1"])
    sx0, sy0, sx1, sy1 = x0 + 8, y0 + 8, x1 - 8, y1 - 14
    d.rectangle((sx0, sy0, sx1, sy1), fill=p["bg0"])
    if on <= 0:
        return (sx0, sy0, sx1, sy1)
    cy = (sy0 + sy1) // 2
    if on < 0.35:  # yatay ince çizgi genişler
        k = on / 0.35
        half = int((sx1 - sx0) / 2 * k)
        d.line((mx - half, cy, mx + half, cy), fill=p["glow"])
    elif on < 0.7:  # çizgi dikeyde açılır
        k = (on - 0.35) / 0.35
        hh = max(1, int((sy1 - sy0) / 2 * k))
        d.rectangle((sx0, cy - hh, sx1, cy + hh), fill=p["light"] if k < 0.5 else p["bg1"])
    else:
        dither_gradient(img, (sx0, sy0, sx1 + 1, sy1 + 1), p["bg1"], p["bg2"])
    return (sx0, sy0, sx1, sy1)

def y2k_window(img, p, box, bar_h=9, tail=None):
    """2000'ler arayüz penceresi: krom çerçeve, başlık çubuğu, üç düğme. İç kutuyu döndürür.
    tail: (taban_x, uç_x, uç_y) verilirse alt kenardan o noktaya konuşma oku çizilir."""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    d.rectangle((x0 - 1, y0 - 1, x1 + 1, y1 + 1), fill=p["bg0"])
    d.rectangle(box, fill=p["night"], outline=p["moon"])
    dither_gradient(img, (x0 + 1, y0 + 1, x1, y0 + bar_h), p["fang"], p["moon"])  # krom
    d.line((x0 + 1, y0 + bar_h, x1 - 1, y0 + bar_h), fill=p["bg0"])
    for i, role in enumerate(("main2", "accent", "moon")):  # sağdan sola düğmeler
        bx = x1 - 8 - i * 8
        d.rectangle((bx, y0 + 2, bx + 5, y0 + bar_h - 2), fill=p[role], outline=p["bg0"])
    if tail:
        tx, ex, ey = tail
        d.polygon([(tx, y1), (ex, ey), (tx + 9, y1)], fill=p["night"], outline=p["moon"])
        d.line((tx + 1, y1, tx + 8, y1), fill=p["night"])  # ok ile pencere birleşsin
    return (x0 + 1, y0 + bar_h + 1, x1 - 1, y1 - 1)

def castle(img, p, base_y, towers, seed=5, t=0.0):
    """Şato silueti. towers: (x, genişlik, yükseklik, "spire" | "wall") listesi."""
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for x, w, h, kind in towers:
        top = base_y - h
        d.rectangle((x, top, x + w, base_y), fill=p["bg0"])
        if kind == "spire":  # sivri çatı, gövdeden 2 px taşar
            d.polygon([(x - 2, top), (x + w // 2, top - int(w * 1.4)), (x + w + 2, top)], fill=p["bg0"])
        else:  # mazgal dişleri
            for mx in range(x, x + w - 1, 6):
                d.rectangle((mx, top - 3, mx + 2, top), fill=p["bg0"])
        for wy in range(top + 5, base_y - 4, 9):  # seyrek, ince gotik pencereler
            for wx in range(x + 4, x + w - 3, 8):
                if rnd.random() < 0.3 and math.sin(t * 2 + wx + wy) > -0.95:
                    d.rectangle((wx, wy, wx, wy + 2), fill=p["accent"] if rnd.random() < 0.6 else p["brown"])

def balustrade(img, p, y, h=40):
    """Taş korkuluk: üst küpeşte, dikmeler, alt kaide. Tuvalin genişliği boyunca uzanır."""
    W = img.size[0]
    d = ImageDraw.Draw(img)
    d.rectangle((0, y, W, y + h), fill=p["bg0"])
    d.rectangle((0, y, W, y + 5), fill=p["bg2"])
    d.line((0, y, W, y), fill=p["brown"])
    d.line((0, y + 6, W, y + 6), fill=p["bg1"])
    for x in range(4, W, 16):
        d.rectangle((x, y + 7, x + 7, y + h - 6), fill=p["bg1"])
        d.rectangle((x - 1, y + h // 2, x + 8, y + h - 10), fill=p["bg2"])  # şişkin orta
        d.line((x, y + 8, x, y + h - 7), fill=p["mid"])  # ay ışığı alan kenar
    d.rectangle((0, y + h - 5, W, y + h), fill=p["bg2"])
    d.line((0, y + h - 5, W, y + h - 5), fill=p["mid"])

# ---------------------------------------------------------------- KALP, ÇİÇEK, TAÇ YAPRAĞI
# Küçük boyutlarda denklem birkaç pikselde şekli bozar; orada elle çizilmiş kalpler kullanılır.
_SMALL_HEARTS = {
    2: ["X.X", "XXX", ".X."],
    3: ["XX.XX", "XXXXX", ".XXX.", "..X.."],
    4: [".XX.XX.", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."],
}

def heart_pulse(t, bpm=70):
    """Kalp atışı: 0..1 arası 'güm-güm'. Her vuruşta biri güçlü, biri zayıf iki tepe."""
    ph = (t * bpm / 60) % 1
    bump = lambda c, w: math.exp(-((ph - c) / w) ** 2)
    return min(1.0, bump(0.06, 0.05) + 0.6 * bump(0.24, 0.05))

def heart(img, p, cx, cy, r, fill="main2", shade="main", shine="moon", outline="bg0"):
    """(cx, cy) merkezli pixel kalp; r yarıçap gibi düşünülebilir (genişlik yaklaşık 2.3 * r).
    r <= 4 ise elle çizilmiş küçük kalp, büyükse kalp eğrisi (x²+y²-1)³ - x²y³ <= 0 kullanılır."""
    r = int(round(r))
    if r <= 0:
        return
    if r in _SMALL_HEARTS or r < 2:
        rows = _SMALL_HEARTS[max(2, r)]
        x0, y0 = cx - len(rows[0]) // 2, cy - len(rows) // 2
        px, (W, H) = img.load(), img.size
        for j, row in enumerate(rows):
            for i, c in enumerate(row):
                if c == "X" and 0 <= x0 + i < W and 0 <= y0 + j < H:
                    px[x0 + i, y0 + j] = p[fill]
        return
    n = int(r * 1.4) + 3
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    u = (xx + 0.5) / r
    v = -(yy + 0.5) / r + 0.12  # eğriyi dikeyde ortala
    inside = (u * u + v * v - 1) ** 3 - u * u * v ** 3 <= 0
    pad = np.pad(inside, 1)
    ring = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~inside
    lower_right = inside & (u - v > 0.95)
    spot = inside & ((u + 0.5) ** 2 + (v - 0.62) ** 2 < 0.05)
    px, (W, H) = img.load(), img.size
    for mask, role in ((ring, outline), (inside, fill), (lower_right, shade), (spot, shine)):
        if role is None:
            continue
        for j, i in zip(*np.nonzero(mask)):
            x, y = cx + i - n, cy + j - n
            if 0 <= x < W and 0 <= y < H:
                px[x, y] = p[role]

def flower(img, p, x, base_y, h, grow, kind="rose", lean=0.0, stem="brown", leaf="brown"):
    """Büyüyen çiçek. grow 0->0.6: sap uzar (yapraklar çıkar), 0.55->1: tomurcuk açar.
    kind: "rose" ya da "tulip". lean: sapın eğilme yönü ve miktarı (-1..1). Çiçeğin tepesini döndürür."""
    clamp = lambda k: max(0.0, min(1.0, k))
    stem_k, bloom = clamp(grow / 0.6), clamp((grow - 0.55) / 0.45)
    length = int(h * stem_k)
    if length <= 0:
        return None
    px, (W, H) = img.load(), img.size
    def put(xx, yy, role):
        if 0 <= xx < W and 0 <= yy < H:
            px[xx, yy] = p[role]
    sx = lambda i: x + int(round(lean * 6 * (i / h) ** 2))  # sap yukarı doğru hafifçe kavislenir
    pts = [(sx(i), base_y - i) for i in range(length)]
    ImageDraw.Draw(img).line(pts, fill=p[stem])  # line, kavisteki kaymalarda boşluk bırakmaz
    for frac, side in ((0.3, -1), (0.55, 1)):  # yapraklar sap o yüksekliğe gelince çıkar
        i = int(h * frac)
        if length > i + 2:
            lx, ly = sx(i), base_y - i
            for dx, dy in ((1, 0), (2, -1), (3, -1), (4, -2), (2, 0), (3, 0)):
                put(lx + side * dx, ly + dy, leaf)
    tx, ty = sx(length - 1), base_y - length + 1
    if bloom <= 0:
        if stem_k > 0.85:  # kapalı tomurcuk
            put(tx, ty - 1, "main")
        return (tx, ty)
    d = ImageDraw.Draw(img)
    if kind == "rose":
        rr = 1 + int(round(4 * bloom))
        cy = ty - rr
        d.ellipse((tx - rr, cy - rr, tx + rr, cy + rr), fill=p["main"], outline=p["main_dk"])
        if rr >= 2:  # iç içe petal halkaları: dış şarap, iç pembe, ortada koyu göbek
            d.ellipse((tx - rr + 1, cy - rr + 1, tx + rr - 1, cy + rr - 2), fill=p["main2"])
        if rr >= 4:
            d.arc((tx - rr + 2, cy - rr + 2, tx + rr - 2, cy + rr - 3), 200, 520, fill=p["main"])
            put(tx + 1, cy - 1, "main_dk")
        put(tx, cy - (rr >= 3), "main_dk")
        if rr >= 3:
            put(tx - rr + 1, cy - 1, "moon"); put(tx - rr + 2, cy - 2, "moon")
        return (tx, cy)
    tw, th = 1 + int(round(2 * bloom)), 2 + int(round(4 * bloom))
    d.rectangle((tx - tw, ty - th, tx + tw, ty - 1), fill=p["main2"])
    put(tx - tw, ty - 1, "main"); put(tx + tw, ty - 1, "main")  # yuvarlak dip
    spread = int(round(bloom))
    for dx in (-tw - spread, 0, tw + spread):  # üç petal ucu, açıldıkça dışa döner
        put(tx + dx, ty - th - 1, "main2")
    for yy in range(ty - th, ty - 1):  # petaller arası gölge
        put(tx, yy, "main")
    put(tx - tw, ty - th, "moon")
    return (tx, ty - th)

def petals(img, p, t, seed=0, n=24, area=None, fall=14, drift=6, density=1.0,
           colors=("main2", "moon")):
    """Süzülen taç yaprakları. Konum zamanın fonksiyonu (rastgele değil): aynı t aynı kareyi verir.
    density 0..1: yaprakların ne kadarı görünsün (sahneye yavaşça girmek için)."""
    W, H = img.size
    x0, y0, x1, y1 = area or (0, 0, W, H)
    rnd = random.Random(seed)
    px = img.load()
    for i in range(n):
        bx, by = rnd.uniform(0, x1 - x0), rnd.uniform(0, y1 - y0)
        speed, ph, fr = fall * rnd.uniform(0.6, 1.4), rnd.uniform(0, 6.28), rnd.uniform(0.8, 1.6)
        if i >= n * density:
            continue
        x = x0 + int(bx + drift * math.sin(t * fr + ph)) % (x1 - x0)
        y = y0 + int(by + speed * t) % (y1 - y0)
        spin = math.sin(t * fr * 2 + ph)  # dönerken yatay, dikey ya da yandan (tek piksel) görünür
        cells = [(0, 0), (1, 0)] if spin > 0.3 else ([(0, 0), (0, 1)] if spin < -0.3 else [(0, 0)])
        col = p[colors[i % len(colors)]]
        for dx, dy in cells:
            if 0 <= x + dx < W and 0 <= y + dy < H:
                px[x + dx, y + dy] = col
