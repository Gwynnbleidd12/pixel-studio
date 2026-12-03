# Kod MIT lisanslıdır. Maskot karakteri (engine/mascot.py ve bu dosyadaki tasarım ve
# ifadeleri), Gwynbleiddev adı ve kanal markası MIT kapsamı dışındadır, tüm hakları saklıdır.
"""Tam boy karakterler. Tüm sprite'lar aynı ızgarada: 64x144 tuval, ayak tabanı y=139.

Koordinatlar büst sprite'ının (48x56) koordinatlarıdır, tuvale OX kadar sağa kaydırılarak
çizilir. Böylece maskotun baş katmanı (mascot.head) tam boy çizimde birebir aynı yere oturur.
"""
import math
from PIL import Image, ImageDraw, ImageOps
from .mascot import head, collar, cursor_pin, outline

CW, CH = 64, 144   # karakter tuvali
OX = 8             # büst koordinatlarından tuvale yatay kayma
FOOT = 139         # ayak tabanının y'si (bütün karakterlerde aynı)


class Pen:
    """Büst koordinatlarında çizer, tuvale OX kadar kaydırır. Renkler palet rolüyle verilir."""

    def __init__(self, img, p, ox=OX, oy=0):
        self.img, self.p, self.ox, self.oy = img, p, ox, oy
        self.d = ImageDraw.Draw(img)

    def _pts(self, pts):
        return [(x + self.ox, y + self.oy) for x, y in pts]

    def poly(self, pts, role):
        self.d.polygon(self._pts(pts), fill=self.p[role])

    def line(self, pts, role):
        self.d.line(self._pts(pts), fill=self.p[role])

    def rect(self, x0, y0, x1, y1, role):
        self.d.rectangle((x0 + self.ox, y0 + self.oy, x1 + self.ox, y1 + self.oy), fill=self.p[role])

    def ellipse(self, x0, y0, x1, y1, role):
        self.d.ellipse((x0 + self.ox, y0 + self.oy, x1 + self.ox, y1 + self.oy), fill=self.p[role])

    def dither(self, pts, roles, value):
        """Çokgeni roller listesindeki tonlarla dither'lı doldurur. value(x, y) büst koordinatında 0..1."""
        dither_fill(self.img, self._pts(pts), [self.p[r] for r in roles],
                    lambda x, y: value(x - self.ox, y - self.oy))

    def px(self, x, y, role):
        x, y = x + self.ox, y + self.oy
        if 0 <= x < self.img.width and 0 <= y < self.img.height:
            self.img.putpixel((x, y), self.p[role] + (255,))


def canvas():
    return Image.new("RGBA", (CW, CH), (0, 0, 0, 0))


def hem(x0, x1, y, step=5, depth=3):
    """Pelerin/etek alt kenarı için zikzak noktaları (x0'dan x1'e)."""
    pts, i = [], 0
    xs = range(x0, x1 + (1 if x1 >= x0 else -1), step if x1 >= x0 else -step)
    for x in xs:
        pts.append((x, y if i % 2 == 0 else y - depth))
        i += 1
    return pts


BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def dither_fill(img, pts, colors, value):
    """Çokgeni renk tonlarıyla doldurur: value(x, y) 0..1 hangi tonun seçileceğini söyler,
    iki ton arasındaki geçişi Bayer 4x4 eşik tablosu piksel piksel karıştırır (yumuşak ama keskin)."""
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    box = mask.getbbox()
    if not box:
        return
    px, mp, n = img.load(), mask.load(), len(colors) - 1
    for y in range(box[1], box[3]):
        for x in range(box[0], box[2]):
            if mp[x, y]:
                v = max(0.0, min(1.0, value(x, y))) * n
                i = int(v)
                if v - i > (BAYER4[y % 4][x % 4] + 0.5) / 16:
                    i += 1
                px[x, y] = tuple(colors[min(i, n)]) + (255,)


def wave(a, b, amp=1.5, period=10.0, phase=0.0, step=2):
    """a'dan b'ye dalgalı kenar noktaları (saç, etek ucu). Kenar dikeyse dalga yatayda,
    yataysa dikeyde sapar. Sapma konumun sinüsü olduğu için komşu kenarlar aynı ritmi paylaşır."""
    (x0, y0), (x1, y1) = a, b
    n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) / step))
    vertical = abs(y1 - y0) >= abs(x1 - x0)
    pts = []
    for i in range(n + 1):
        k = i / n
        x, y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
        s = amp * math.sin((y if vertical else x) * 2 * math.pi / period + phase)
        pts.append((round(x + s), round(y)) if vertical else (round(x), round(y + s)))
    return pts


# ---------------------------------------------------------------- MASKOT (tam boy)
def _flare(flare, top=72, bottom=129):
    """Pelerinin alt kısmını yana savurur (dönerken): üstte 0, etek ucunda flare piksel."""
    return lambda pts: [(x + flare * max(0, y - top) / (bottom - top), y) for x, y in pts]


def mascot_front(p, mouth="closed", blink=False, arms=True, flare=0.0, gaze="ahead", head_dx=0, head_dy=0):
    """Maskot, önden. Baş ve yaka büst sprite'ı ile birebir aynı.
    arms=False: kollar ayrı katmanda çizilecek (taşıma). flare: pelerinin yana savrulması (piksel).
    gaze="down", head_dx/head_dy: başı hafifçe eğip aşağı bakma (kucağındakine bakarken)."""
    img = canvas()
    g = Pen(img, p)
    fl = _flare(flare)
    # pelerin: dış yüz ve astar (bacakların arkasında görünen koyu iç)
    g.poly(fl([(6, 44), (14, 39), (34, 39), (42, 44), (44, 72), (47, 129)] + hem(47, 1, 129) +
              [(1, 129), (4, 72)]), "main")
    g.poly(fl([(15, 44), (33, 44), (37, 80), (41, 125), (7, 125), (11, 80)]), "main_dk")
    g.line(fl([(6, 46), (3, 98), (1, 127)]), "main2")              # ay ışığı alan kenar
    g.line(fl([(5, 62), (3, 124)]), "main_dk"); g.line(fl([(43, 62), (45, 124)]), "main_dk")  # kıvrımlar
    # bacaklar ve çizmeler
    g.rect(18, 79, 23, 129, "cloth"); g.rect(25, 79, 30, 129, "cloth")
    g.line([(18, 80), (18, 128)], "cloth_hi")
    g.poly([(17, 128), (23, 128), (23, 139), (14, 139), (14, 136), (17, 135)], "hair")
    g.poly([(25, 128), (31, 128), (31, 135), (34, 136), (34, 139), (25, 139)], "hair")
    g.line([(18, 129), (22, 129)], "hair_hi"); g.line([(26, 129), (30, 129)], "hair_hi")
    # gövde (tunik) ve kemer
    g.poly([(15, 40), (33, 40), (31, 79), (17, 79)], "cloth")
    g.line([(24, 43), (24, 75)], "cloth_hi")
    g.rect(17, 76, 31, 78, "hair"); g.rect(23, 76, 25, 78, "accent")
    # kollar ve eller
    if arms:
        g.poly([(14, 40), (17, 43), (16, 60), (15, 76), (11, 76), (11, 58), (12, 44)], "cloth")
        g.poly([(34, 40), (31, 43), (32, 60), (33, 76), (37, 76), (37, 58), (36, 44)], "cloth")
        g.line([(11, 47), (11, 74)], "cloth_hi")
        g.rect(11, 77, 14, 80, "skin_sh"); g.rect(34, 77, 37, 80, "skin_sh")
        g.px(12, 77, "skin"); g.px(35, 77, "skin")
    collar(g.d, p, OX)
    layer = head(p, mouth, blink, gaze)
    img.paste(layer, (OX + head_dx, head_dy), layer)
    cursor_pin(img, p, 6 + OX, 46)
    return outline(img, p)


def mascot_back(p, flare=0.0):
    """Maskot, arkadan: pelerin sırtı tamamen örter; uzun saç, yaka, kulak uçları, çizme topukları."""
    img = canvas()
    g = Pen(img, p)
    fl = _flare(flare)
    g.rect(17, 120, 23, 139, "hair"); g.rect(25, 120, 31, 139, "hair")      # çizmeler (topuk)
    g.line([(18, 129), (22, 129)], "hair_hi"); g.line([(26, 129), (30, 129)], "hair_hi")
    g.poly(fl([(8, 44), (14, 39), (34, 39), (40, 44), (44, 72), (47, 129)] + hem(47, 1, 129) +
              [(1, 129), (4, 72)]), "main")
    for x0, x1 in ((16, 12), (24, 24), (32, 36)):                            # sırttaki kıvrımlar
        g.line(fl([(x0, 50), (x1, 126)]), "main_dk")
    g.line(fl([(8, 46), (3, 98), (1, 127)]), "main2")
    # yaka arkadan
    g.poly([(10, 44), (5, 21), (9, 24), (17, 37)], "main"); g.poly([(38, 44), (43, 21), (39, 24), (31, 37)], "main")
    g.line([(5, 21), (9, 38)], "main2")
    # kulak uçları, sonra saç (uçlar saçın dışında kalır)
    g.poly([(17, 20), (9, 12), (12, 19), (17, 23)], "skin_sh"); g.poly([(30, 20), (38, 12), (35, 19), (30, 23)], "skin_sh")
    g.ellipse(15, 8, 32, 30, "hair")
    g.poly([(14, 16), (33, 16), (34, 46), (30, 50), (24, 47), (18, 50), (13, 46)], "hair")
    for x in (17, 21, 26, 30):
        g.line([(x, 14), (x, 44)], "hair_hi" if x in (17, 26) else "hair")
    g.line([(19, 10), (25, 8)], "hair_hi")
    return outline(img, p)


def mascot_head_side(g, mouth="closed", blink=False):
    """Maskotun yandan (sağa bakan) başı: aynı saç, beyaz tutam, kulak ucu, amber göz."""
    g.poly([(19, 17), (11, 8), (15, 16), (19, 20)], "skin_sh")            # kulak ucu
    g.poly([(14, 12), (22, 7), (28, 8), (31, 12), (31, 16), (22, 18), (20, 24), (20, 46),
            (13, 48), (12, 30), (12, 18)], "hair")                        # arkaya dökülen saç
    g.line([(14, 20), (14, 44)], "hair_hi")
    g.rect(21, 30, 25, 40, "skin_sh")                                     # boyun
    g.poly([(22, 12), (29, 12), (31, 17), (31, 22), (33, 26), (31, 27), (31, 29), (30, 31),
            (29, 33), (25, 35), (22, 33), (21, 24)], "skin")              # yüz profili
    g.line([(24, 34), (28, 33)], "skin_sh"); g.px(32, 27, "skin_sh")
    g.poly([(18, 9), (24, 6), (29, 7), (32, 11), (32, 15), (30, 18), (29, 15), (27, 19), (25, 14),
            (22, 18), (20, 15), (18, 13)], "hair")                        # perçem
    g.line([(20, 8), (25, 6)], "hair_hi")
    g.line([(28, 7), (25, 13)], "streak"); g.line([(29, 8), (26, 14)], "streak")
    g.line([(25, 13), (25, 17)], "streak"); g.px(26, 15, "moon")
    g.line([(27, 19), (30, 19)], "lid")
    if blink:
        g.line([(27, 22), (30, 22)], "lid")
    else:
        g.line([(27, 21), (30, 21)], "lid")
        g.rect(29, 22, 30, 22, "accent"); g.px(29, 22, "glow")
    if mouth == "smirk":
        g.px(30, 30, "skin_dk"); g.px(31, 29, "skin_dk")
    else:
        g.line([(30, 30), (31, 30)], "skin_dk")
    g.poly([(19, 18), (22, 19), (21, 42), (18, 46), (17, 30)], "hair")     # omuza düşen tutam
    g.line([(20, 24), (20, 40)], "hair_hi")


def limb(g, a, b, c, width, role):
    """İki parçalı uzuv (omuz-dirsek-bilek ya da kalça-diz-ayak): kalın çizgi, eklem yuvarlak."""
    g.d.line(g._pts([a, b, c]), fill=g.p[role], width=width, joint="curve")


def leg(g, hip, dx, lift, floor_y, width, role):
    """Bacak: kalçadan ayağa. dx ayağın kalçaya göre ileri/geri kayması, lift yerden kalkma.
    Ayak kalkınca diz öne çıkar. Ayak noktasını (çizmenin üstü) döndürür."""
    foot = (hip[0] + dx, floor_y - lift)
    knee = ((hip[0] + foot[0]) / 2 + lift * 0.7, (hip[1] + foot[1]) / 2)
    limb(g, hip, knee, foot, width, role)
    return foot


def arm_end(shoulder, length, angle):
    """Omuzdan açıyla (derece, 0 = aşağı, + = ileri/sağa) uzanan kolun bilek noktası."""
    a = math.radians(angle)
    return (shoulder[0] + length * math.sin(a), shoulder[1] + length * math.cos(a))


def walk_cycle(phase, stride=7, lift=3):
    """Yürüyüş evresi (0..1) -> (öndeki ayak (dx, kalkış), arkadaki ayak (dx, kalkış), gövde inişi).
    Ayak ileri giderken havadadır; bacaklar yan yana geçerken gövde 1 px yükselir."""
    th = 2 * math.pi * phase
    s, c = math.sin(th), math.cos(th)
    return (stride * s, lift * max(0.0, c)), (-stride * s, lift * max(0.0, -c)), (-1 if abs(s) < 0.5 else 0)


def frame_at(frames, t, fps=8):
    """Kare listesinden t saniyesindeki kare (döngü)."""
    return frames[int(t * fps) % len(frames)]


def lerp_pt(a, b, k):
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)


def arm_layer(p, shoulder, elbow, wrist, width=5, role="cloth", hand="skin_sh", oy=0):
    """Tek başına kol katmanı (kenar çizgili). Sarılırken kol karşıdakinin önünden geçsin diye
    gövdeden ayrı çizilir ve iki karakterin üstüne yapıştırılır."""
    img = canvas()
    g = Pen(img, p, oy=oy)
    limb(g, shoulder, elbow, wrist, width, role)
    g.rect(round(wrist[0]) - 2, round(wrist[1]) - 1, round(wrist[0]) + 1, round(wrist[1]) + 2, hand)
    return outline(img, p)


def mascot_side(p, mouth="closed", blink=False, step=None, arm=0.0, cape=0.0):
    """Maskot, yandan (sağa bakıyor). Sola bakması için ImageOps.mirror kullanılmaz,
    çünkü beyaz tutam ve rozet yer değiştirir; bunun yerine ayrı çizim gerekir.
    step: yürüyüş evresi 0..1 (None = ayakta). arm: öndeki kolun açısı (derece, + ileri).
    cape: pelerinin alt ucunun geriye savrulması (piksel)."""
    img = canvas()
    if step is None:
        front, back, bob = (1, 0), (-2, 0), 0
    else:
        front, back, bob = walk_cycle(step)
    g, floor = Pen(img, p, oy=bob), Pen(img, p)
    sway = lambda pts: [(x - cape * max(0, y - 70) / 59, y) for x, y in pts]
    # pelerin sırtta, geriye doğru açılır
    g.poly(sway([(14, 40), (19, 37), (23, 40), (22, 80), (27, 129)] + hem(27, 3, 129) +
                [(3, 129), (6, 100), (9, 70)]), "main")
    g.poly(sway([(18, 46), (22, 46), (22, 80), (25, 124), (14, 124), (15, 80)]), "main_dk")
    g.line(sway([(13, 42), (8, 72), (5, 126)]), "main2")
    g.line(sway([(10, 76), (7, 126)]), "main_dk")
    # yüksek yaka (başın arkasında)
    g.poly([(14, 42), (11, 20), (15, 24), (20, 36)], "main")
    g.poly([(15, 40), (13, 26), (18, 36)], "main_dk")
    g.line([(11, 20), (14, 38)], "main2")
    # bacaklar: arkadaki koyu, öndeki normal; çizmeler yerde (zıplamaz)
    for (dx, lift), hx, role in ((back, 22, "hair_hi"), (front, 24.5, "cloth")):
        fx, fy = leg(floor, (hx, 79 + bob), dx, lift, 129, 5, role)
        fx = round(fx); fy = round(fy)
        floor.poly([(fx - 4, fy - 1), (fx + 2, fy - 1), (fx + 2, fy + 6), (fx + 6, fy + 7),
                    (fx + 6, fy + 10), (fx - 4, fy + 10)], "hair")
        floor.line([(fx - 3, fy), (fx + 1, fy)], "hair_hi")
    # gövde, kemer
    g.poly([(19, 39), (28, 39), (29, 60), (28, 79), (19, 79), (18, 60)], "cloth")
    g.rect(19, 76, 28, 78, "hair"); g.rect(27, 76, 28, 78, "accent")
    # öndeki kol: omuzdan döner, el bilekte (arm=None: kol ayrı katmanda çizilecek)
    if arm is not None:
        sh = (23.5, 43)
        wr = arm_end(sh, 33, arm)
        el = arm_end(sh, 17, arm - 6)
        limb(g, sh, el, wr, 5, "cloth")
        g.rect(round(wr[0]) - 2, round(wr[1]), round(wr[0]) + 1, round(wr[1]) + 3, "skin_sh")
        g.px(round(wr[0]), round(wr[1]), "skin")
    mascot_head_side(g, mouth, blink)
    return outline(img, p)


# ---------------------------------------------------------------- MASKOT POZLARI (kare listeleri)
def mascot_walk(p, n=8):
    """Yürüyüş döngüsü (sağa). Kol bacağın tersine sallanır, pelerin geriye savrulur."""
    frames = []
    for i in range(n):
        ph = i / n
        frames.append(mascot_side(p, step=ph, arm=-16 * math.sin(2 * math.pi * ph),
                                  cape=3 + math.sin(4 * math.pi * ph)))
    return frames


REACH_ANGLE = 45   # el ele tutuşurken kolun açısı: bilek y≈66 (göğüs hizası)


def mascot_reach(p, n=4, mouth="closed"):
    """Elini ileri uzatma (el ele tutuşma). Son kare: el uzanmış."""
    return [mascot_side(p, mouth=mouth, arm=REACH_ANGLE * (i + 1) / n) for i in range(n)]


# Sarılma: kol omuzdan öne ve aşağı uzanıp karşıdakinin beline sarılır (büst koordinatı).
HUG_SHOULDER, HUG_ELBOW, HUG_WRIST = (23.5, 43), (33, 58), (42, 63)


def mascot_hug(p, n=4):
    """Sarılma kolu: aşağı sarkan koldan sarılan kola n kare. Gövde için mascot_side(arm=None)."""
    hang_el, hang_wr = arm_end(HUG_SHOULDER, 17, -6), arm_end(HUG_SHOULDER, 33, 0)
    return [arm_layer(p, HUG_SHOULDER, lerp_pt(hang_el, HUG_ELBOW, (i + 1) / n),
                      lerp_pt(hang_wr, HUG_WRIST, (i + 1) / n)) for i in range(n)]


# ---------------------------------------------------------------- SAHNE YARDIMCILARI
def lean_head(sprite, cut_y, dx, dy):
    """Başı eğer: sprite'ın cut_y üstünü (dx, dy) kadar kaydırır. Boyunda boşluk kalmasın diye
    baş, 0'dan hedefe kadar her ara konuma tekrar yapıştırılır (en son en öndeki kalır)."""
    w, h = sprite.size
    head_part = sprite.crop((0, 0, w, cut_y))
    out = sprite.copy()
    out.paste((0, 0, 0, 0), (0, 0, w, cut_y))
    n = max(abs(dx), abs(dy), 1)
    for i in range(n + 1):
        out.paste(head_part, (round(dx * i / n), round(dy * i / n)), head_part)
    return out


def silhouette(sprite, color, k):
    """Sprite'ı k oranında (0..1) düz bir renge (siluete) çevirir. Ara değerler Bayer
    deseniyle karışır, böylece renk yumuşak ve yine piksel piksel geçer."""
    if k <= 0:
        return sprite
    out = sprite.copy()
    px, w, h = out.load(), *out.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a and k > (BAYER4[y % 4][x % 4] + 0.5) / 16:
                px[x, y] = (*color, a)
    return out
