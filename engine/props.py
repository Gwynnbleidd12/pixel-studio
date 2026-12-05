"""Sahnelerde tekrar kullanılan pixel objeler. Hepsi paletteki rol isimleriyle boyanır."""
from .pixelkit import *
import random
from . import safe_zone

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

@tracked("y2k_window")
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

# ---------------------------------------------------------------- HUD (ekran üstü bilgi katmanı)
# Hepsi blood_coal rolleriyle boyanır, yazılar Pixelify 16 (X2 flaşı 32).
# Pixelify 16 ölçüleri (title): büyük harf gövdesi y+4..y+14, İ noktası y+1, kuyruklar (g, Ç) y+17'ye iner.
# Bu yüzden yazı kutuları 21 px yüksek ve yazı kutunun 1 px altından başlar: üstte ve altta eşit boşluk.
HUD_H = 21

def _chip(img, p, x, y, text, fg="light", bg="bg0", border="mid", pad=4, lead=0, kind="title"):
    """Yazı kutusu: kontur + iç renk + yazı. lead: yazıdan önce bırakılacak (ikon) boşluğu.
    Kutuyu (x0, y0, x1, y1) olarak döndürür."""
    w = text_width(text, kind, 16) + 2 * pad + lead
    box = (x, y, x + w, y + HUD_H - 1)
    d = ImageDraw.Draw(img)
    d.rectangle(box, fill=p[bg], outline=p[border])
    draw_text(img, (x + pad + lead, y + 1), text, p[fg], kind, 16)
    return box

def _dashed(img, a, b, col, on=2, off=2):
    """Kesikli çizgi: Bresenham ile piksel piksel ilerler, 'on' piksel boya, 'off' piksel atla."""
    px = img.load()
    W, H = img.size
    (x0, y0), (x1, y1) = (int(a[0]), int(a[1])), (int(b[0]), int(b[1]))
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err, i = dx + dy, 0
    while True:
        if i % (on + off) < on and 0 <= x0 < W and 0 <= y0 < H:
            px[x0, y0] = col
        if (x0, y0) == (x1, y1):
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy; x0 += sx
        if e2 <= dx:
            err += dx; y0 += sy
        i += 1

def _dashed_rect(img, box, col, on=3, off=2):
    x0, y0, x1, y1 = box
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        _dashed(img, a, b, col, on, off)

def _icon(img, p, kind, x, y, role="accent"):
    """9 px yüksekliğinde oynatıcı ikonları. Font bu sembolleri çizemediği için elle çiziyoruz.
    Genişliği döndürür."""
    d = ImageDraw.Draw(img)
    c = p[role]
    if kind in ("play", "▶"):
        d.polygon([(x, y), (x, y + 8), (x + 4, y + 4)], fill=c)
        return 5
    if kind in ("pause", "❚❚"):
        d.rectangle((x, y, x + 1, y + 8), fill=c); d.rectangle((x + 4, y, x + 5, y + 8), fill=c)
        return 6
    if kind in ("ff", "▶▶"):
        d.polygon([(x, y), (x, y + 8), (x + 4, y + 4)], fill=c)
        d.polygon([(x + 5, y), (x + 5, y + 8), (x + 9, y + 4)], fill=c)
        return 10
    if kind in ("rec", "●"):
        d.ellipse((x, y + 1, x + 6, y + 7), fill=p["main2"])
        return 7
    return 0

@tracked("hud_badge")
def hud_badge(img, p, text, icon="play", xy=None):
    """Sol üst rozet: '▶ GERÇEK HIZ', '❚❚ 720 KAT YAVAŞ'. icon: play/pause/ff/rec ya da
    ▶/❚❚/▶▶/● sembolü ya da None. Kutuyu döndürür.
    xy verilmezse: v1 (6, 6), v2 düzeni (safe_zone.use_layout) TOP_BAND'in sol üstü."""
    x, y = xy or safe_zone.default_xy("hud_badge") or (6, 6)
    probe = Image.new("RGB", (16, 16))
    lead = _icon(probe, p, icon, 0, 0) + 4 if icon else 0
    box = _chip(img, p, x, y, text, "light", "bg0", "main", pad=5, lead=lead)
    ImageDraw.Draw(img).line((box[0] + 1, box[1] + 1, box[2] - 1, box[1] + 1), fill=p["bg2"])  # üst parlama
    if icon:
        _icon(img, p, icon, x + 5, y + 6)
    return box

@tracked("chapter_tag")
def chapter_tag(img, p, number, text, xy=None):
    """Sol alt bölüm etiketi: bordo kutuda '01', yanında bölüm adı, altında amber çizgi."""
    W, H = img.size
    x, y = xy or safe_zone.default_xy("chapter_tag") or (6, H - 6 - HUD_H - 2)
    num = f"{number:02d}" if isinstance(number, int) else str(number)
    nb = _chip(img, p, x, y, num, "light", "main", "bg0", pad=4)
    tb = _chip(img, p, nb[2] + 1, y, text, "light", "bg0", "bg0", pad=5)
    ImageDraw.Draw(img).rectangle((nb[0], y + HUD_H, tb[2], y + HUD_H + 1), fill=p["accent"])
    return (nb[0], y, tb[2], y + HUD_H + 1)

@tracked("budget_bar")
def budget_bar(img, p, segments, max_ms=33.4, overflow=True, xy=None, w=None,
               budget_ms=16.7, tag="temsili", h=10):
    """Kare süresi çubuğu. segments: [(ms, rol)] ya da [(ms, rol, ad)] (ad çizilmez, okunurluk
    için listede durabilir). Çubuk 0..max_ms aralığını w piksele yayar; budget_ms çizgisi
    (16,7 ms = saniyede 60 kare) işaretlenir. overflow=True: çizgiyi aşan kısım bordo (main2).
    tag: sağ üste küçük not ('temsili' = gerçek ölçüm değil); None ise yazılmaz.
    xy/w verilmezse: v1 (16, 200) ve 238; v2 düzeni MID_BAND'in üstü, güvenli kutu genişliği."""
    v2 = safe_zone.layout() == "v2"
    x, y = xy or safe_zone.default_xy("budget_bar") or (16, 200)
    w = w or ((safe_zone.SAFE[2] - safe_zone.SAFE[0] - 2) if v2 else 238)
    d = ImageDraw.Draw(img)
    scale = w / max_ms
    bx = x + round(budget_ms * scale)
    d.rectangle((x - 1, y - 1, x + w + 1, y + h), fill=p["bg0"], outline=p["mid"])
    d.rectangle((x, y, x + w, y + h - 1), fill=p["bg1"])
    cur = 0.0
    for seg in segments:
        ms, role = seg[0], seg[1]
        a, b = x + round(cur * scale), x + round(min(cur + ms, max_ms) * scale)
        if b > a:
            d.rectangle((a, y, b - 1, y + h - 1), fill=p[role])
            if overflow and b > bx:  # bütçeyi aşan kısım
                d.rectangle((max(a, bx), y, b - 1, y + h - 1), fill=p["main2"])
                for sx in range(max(a, bx), b, 4):  # çapraz tarama: taşma bir bakışta okunsun
                    d.line((sx, y + h - 1, min(b - 1, sx + h - 1), y + max(0, h - 1 - (b - 1 - sx))), fill=p["main"])
            if a > x:
                d.line((a, y, a, y + h - 1), fill=p["bg0"])  # dilim ayracı
        cur += ms
        if cur >= max_ms:
            break
    # 16,7 işareti
    d.rectangle((bx, y - 4, bx, y + h + 3), fill=p["light"])
    label = f"{budget_ms:g}".replace(".", ",") + " ms"
    lw = text_width(label, "title", 16)
    lx = min(max(x, bx - lw // 2), x + w - lw)
    draw_text(img, (lx, y + h + 1), label, p["light"], "title", 16, outline=p["bg0"])
    if tag:
        draw_text(img, (x + w - text_width(tag, "body", 16), y - 19), tag, p["mid"], "body", 16)
    return (x - 1, y - 1, x + w + 1, y + h + 18)

@tracked("callout_label")
def callout_label(img, p, text, target_xy, box_xy=None, role="accent"):
    """Bir parçayı gösteren etiket: hedefte halka, oradan kutuya kesikli çizgi, kutuda yazı.
    box_xy verilmezse kutu hedefin sol üstüne konur (tuvalden taşmayacak şekilde)."""
    W, H = img.size
    tx, ty = target_xy
    tw = text_width(text, "title", 16) + 8
    if box_xy is None:
        box_xy = (min(max(4, tx - tw - 18), W - tw - 4), max(4, ty - HUD_H - 22))
    bx, by = box_xy
    # çizgi kutunun hedefe en yakın kenar ortasından çıkar
    cx = bx + tw if tx > bx + tw else (bx if tx < bx else tx)
    cy = by + HUD_H if ty > by + HUD_H else (by if ty < by else by + HUD_H // 2)
    _dashed(img, (cx, cy), (tx, ty), p[role], 2, 1)
    d = ImageDraw.Draw(img)
    d.ellipse((tx - 3, ty - 3, tx + 3, ty + 3), outline=p[role])
    d.point((tx, ty), fill=p["glow"])
    return _chip(img, p, bx, by, text, "light", "bg0", role, pad=4)

_ARROWS = {"←": (-1, 0), "→": (1, 0), "↑": (0, -1), "↓": (0, 1)}

@tracked("key_icon")
def key_icon(img, p, x, y, label, pressed=False):
    """Basılabilen tuş: kemik renkli yüz, altında 3 px tuş yüksekliği. Basılınca yüz 2 px
    aşağı iner, amber olur. Ok tuşları (←→↑↓) elle çizilir. Kutuyu döndürür."""
    d = ImageDraw.Draw(img)
    arrow = _ARROWS.get(label)
    tw = 7 if arrow else text_width(label, "title", 16)
    w = max(18, tw + 10)
    fh = 19                       # yüz yüksekliği
    sink = 2 if pressed else 0
    d.rectangle((x - 1, y - 1, x + w, y + fh + 3), fill=p["bg0"])            # kontur
    d.rectangle((x, y + sink + fh - 2, x + w - 1, y + fh + 2), fill=p["mid"])  # tuşun yan yüzü
    face = (x, y + sink, x + w - 1, y + sink + fh - 1)
    d.rectangle(face, fill=p["accent" if pressed else "light"], outline=p["bg0"])
    d.line((x + 1, y + sink + 1, x + w - 2, y + sink + 1), fill=p["glow"])      # üst parlama
    ink = p["bg0"]
    if arrow:
        cx, cy = x + w // 2, y + sink + fh // 2
        ax, ay = arrow
        tip = (cx + 3 * ax, cy + 3 * ay)
        d.line((cx - 3 * ax, cy - 3 * ay, tip[0], tip[1]), fill=ink)
        d.polygon([tip, (tip[0] - 3 * ax - 3 * ay, tip[1] - 3 * ay - 3 * ax),
                   (tip[0] - 3 * ax + 3 * ay, tip[1] - 3 * ay + 3 * ax)], fill=ink)
    else:
        draw_text(img, (x + (w - tw) // 2, y + sink), label, ink, "title", 16)
    return (x - 1, y - 1, x + w, y + fh + 3)

@tracked("vector_arrow")
def vector_arrow(img, p, start, vec, label=None, role="accent"):
    """Fizik oku: start noktasından vec kadar (piksel). Hız için 'accent', yerçekimi için
    'main2' önerilir. 2 px gövde, siyah kontur, üçgen uç. label uçta küçük kutuda yazar."""
    d = ImageDraw.Draw(img)
    x0, y0 = start
    x1, y1 = x0 + vec[0], y0 + vec[1]
    L = math.hypot(vec[0], vec[1]) or 1
    ux, uy = vec[0] / L, vec[1] / L          # yön
    nx, ny = -uy, ux                         # dik yön
    hx, hy = x1 - ux * 6, y1 - uy * 6        # uç üçgeninin tabanı
    head = [(x1 + ux, y1 + uy), (hx + nx * 5, hy + ny * 5), (hx - nx * 5, hy - ny * 5)]
    d.line((x0, y0, hx, hy), fill=p["bg0"], width=4)
    d.polygon([(x + ux, y + uy) for x, y in head], fill=p["bg0"])
    d.line((x0, y0, hx, hy), fill=p[role], width=2)
    d.polygon(head, fill=p[role])
    if label:
        lw = text_width(label, "title", 16) + 8
        lx = x1 + (6 if ux >= 0 else -lw - 6)
        ly = y1 - HUD_H // 2 + (8 if uy > 0.5 else (-8 if uy < -0.5 else 0))
        _chip(img, p, int(lx), int(ly), label, "light", "bg0", role, pad=4)

def hitbox_outline(img, p, rect, blink=True):
    """Çarpışma kutusu. blink=True: kesikli bordo kenar + parlak köşeler (açık faz);
    False: sadece sönük köşeler (kapalı faz). Yanıp sönmeyi çağıran kod kareye göre
    değiştirir (ör. blink = (kare // 4) % 2 == 0), böylece hızı cue'lar belirler."""
    x0, y0, x1, y1 = rect
    if blink:
        _dashed_rect(img, rect, p["main2"], 2, 2)
    col = p["glow"] if blink else p["main"]
    d = ImageDraw.Draw(img)
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line((cx, cy, cx + 3 * sx, cy), fill=col)
        d.line((cx, cy, cx, cy + 3 * sy), fill=col)

@tracked("thought_bubble")
def thought_bubble(img, p, text, anchor, box_xy=None, max_w=140):
    """Pixel düşünce balonu: kenarları tümsekli bulut + düşünen kafaya inen 3 küçük daire.
    anchor: düşünen kafanın tepesi. box_xy verilmezse balon anchor'ın sağ üstüne konur."""
    lines = wrap(text, max_w, "body", 16)
    tw = max(text_width(l, "body", 16) for l in lines)
    w, h = tw + 16, len(lines) * 14 + 12
    ax, ay = anchor
    bx, by = box_xy or (min(img.size[0] - w - 6, ax + 4), ay - h - 26)
    d = ImageDraw.Draw(img)
    ink, fill = p["bg0"], p["light"]
    bumps = [(bx + i, by) for i in range(6, w - 4, 11)] + [(bx + i, by + h) for i in range(10, w - 4, 11)]
    bumps += [(bx, by + j) for j in range(8, h - 4, 11)] + [(bx + w, by + j) for j in range(6, h - 4, 11)]
    for r, col in ((7, ink), (6, fill)):    # önce kontur halkaları, sonra içi: bulut kenarı
        for cx, cy in bumps:
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
        if r == 7:
            d.rounded_rectangle((bx - 1, by - 1, bx + w + 1, by + h + 1), radius=6, fill=ink)
    d.rounded_rectangle((bx, by, bx + w, by + h), radius=6, fill=fill)
    for k, r in ((0.35, 4), (0.65, 3), (0.9, 2)):  # kafaya inen daireler
        cx = int(bx + 14 + (ax - bx - 14) * k)
        cy = int(by + h + 6 + (ay - by - h - 6) * k)
        d.ellipse((cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1), fill=ink)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)
    for i, l in enumerate(lines):
        draw_text(img, (bx + (w - text_width(l, "body", 16)) // 2, by + 3 + i * 14), l, ink, "body", 16)
    return (bx, by, bx + w, by + h)

@tracked("buffer_frame")
def buffer_frame(img, p, rect, label, role="moon"):
    """Kesikli çerçeve + sol üstte etiket sekmesi: 'ARKA TAMPON' gibi. Y2K soğuk tonda."""
    _dashed_rect(img, rect, p[role], 3, 2)
    x0, y0 = rect[0], rect[1]
    return _chip(img, p, x0, y0 - HUD_H + 1, label, role, "night", role, pad=4)

_X2_TWO = [("...#########...", 3), ("####.......####", 3), ("...........####", 3),
           ("........#####..", 2), (".....#####.....", 2), ("..#####........", 2),
           ("####...........", 3), ("###############", 3)]

def _x2_two():
    """X2 flaşı için 15x21 elle çizilmiş '2' maskesi (alt kenarı düz, '8'e benzemez)."""
    rows = [r for r, n in _X2_TWO for _ in range(n)]
    m = Image.new("1", (len(rows[0]), len(rows)))
    m.putdata([255 if c == "#" else 0 for r in rows for c in r])
    return m

# x2_flash izlenmez: ışınlar ve parlama ekran efekti; içindeki "X" yazısı draw_text ile izlenir
def x2_flash(img, p, t, center=None):
    """Kısa 'X2' flaşı. t: 0..1 ilerleme (ör. 10 karede bir cue'nun yaşı / 10).
    0-0.15: ekran dither'lı parlar; 0-0.2: yazı 2 px zıplar; 0.6 sonrası yazı Bayer
    deseniyle dağılarak kaybolur (yumuşak saydamlık yerine)."""
    if not 0 <= t < 1:
        return
    W, H = img.size
    cx, cy = center or (W // 2, H // 2)
    d = ImageDraw.Draw(img)
    if t < 0.15:  # anlık parlama: merkezde yoğun, kenara doğru seyrek dither
        dither_circle(img, cx, cy, W * 0.55, p["glow"], density=(0.15 - t) / 0.15 * 0.45)
    for i in range(8):  # ışınlar
        a = i * math.pi / 4 + math.pi / 8
        r0, r1 = 26 + 30 * t, 34 + 60 * ease_out(min(1, t * 1.5))
        d.line((cx + math.cos(a) * r0, cy + math.sin(a) * r0, cx + math.cos(a) * r1, cy + math.sin(a) * r1),
               fill=p["accent"] if i % 2 else p["glow"], width=2)
    layer = img.copy()
    pop = -2 if t < 0.1 else (-1 if t < 0.2 else 0)
    xw = text_width("X", "title", 32)
    tw = xw + 3 + 15
    x, y = cx - tw // 2, cy - 19 + pop
    draw_text(layer, (x, y), "X", p["accent"], "title", 32, outline=p["bg0"], shadow=p["main"])
    # Pixelify 32'nin "2"si altta kapanıyor ve "8" gibi okunuyor. Fontu global değiştirmek
    # video 001'deki "2006" karelerini değiştirirdi; bu yüzden X2'nin 2'si burada elle çizilir.
    d2 = ImageDraw.Draw(layer)
    mx, my = x + xw + 3, y + 9
    for ox, oy, col in [(dx, dy, p["bg0"]) for dx in (-1, 0, 1) for dy in (-1, 0, 1)] + \
                       [(1, 2, p["main"]), (0, 0, p["accent"])]:
        d2.bitmap((mx + ox, my + oy), _x2_two(), fill=col)
    if t > 0.6:  # dağılarak kaybol
        k = (t - 0.6) / 0.4
        yy, xx = np.mgrid[0:H, 0:W]
        keep = BAYER4[yy % 4, xx % 4] >= k
        out = np.where(keep[..., None], np.array(layer), np.array(img))
        img.paste(Image.fromarray(out.astype(np.uint8)))
    else:
        img.paste(layer)

@tracked("fps_counter")
def fps_counter(img, p, value, xy=None, warn=30):
    """Sağ alt kare hızı sayacı. 'warn' altına düşünce bordo olur."""
    W, H = img.size
    text = f"{int(round(value))} FPS"
    w = text_width(text, "title", 16) + 8
    x, y = xy or safe_zone.default_xy("fps_counter", w) or (W - 6 - w, H - 6 - HUD_H)
    low = value < warn
    return _chip(img, p, x, y, text, "main2" if low else "accent", "bg0", "main2" if low else "mid", pad=4)
