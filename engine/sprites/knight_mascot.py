# Kod MIT lisanslıdır. Maskot karakteri (bu dosyadaki vampir şövalye tasarımı dahil),
# Gwynbleiddev adı ve kanal markası MIT kapsamı dışındadır, tüm hakları saklıdır (TRADEMARK.md).
"""Vampir şövalye maskot: video 004 için ince, uzun tam boy sprite (22x44), önden.

Chibi'den (engine/sprites/chibi_mascot.py) ayrı bir tasarım; chibi'ye dokunmaz.
Oranlar: baş saç dahil 9 satır (boyun ~1/5'i), omuzlar 12 px (x 5-16), pelerin omuzdan
dik düşer, bacakların arkasında daralıp sivri biter. Zırh vücudu genişletmez.

Korunan imzalar (v3 büst, engine/mascot.py):
  uzun siyah saç (göğse iner), kâkülde beyaz tutam (W), amber gözler (E),
  yüksek sivri bordo yaka (R/M, başın iki yanında), saçın arkasından sadece ucu
  görünen sivri kulaklar (S, 4-5. satır), pelerinde amber cursor rozeti (E + B kuyruk).
Şövalye: koyu göğüslük (D mid + 1 bg1 gölge), küçük omuzluk ve dizlik, ince moon (N) parlamalar.

Kareler: idle (2 kare nefes), blink, attack (hazırlık, savurma, takip; iki elle kılıç).

    frames = knight_frames(p)                    # {"idle": [2], "blink": [1], "attack": [3]}
    draw_knight(img, p, x, y, "idle", i)         # (x, y) sol üst
    draw_knight_idle_sword(img, p, x, y, i)      # sırtında iki el kılıcıyla
"""
from functools import lru_cache
from PIL import Image
from .grid import from_rows, outline, flip

W, H = 22, 44
FOOT_Y = 42          # ayak tabanı; 43. satır kontura kalır

#      0123456789012345678901
IDLE = [
    "......................",  # 0
    "........HHHHHH........",  # 1  saç
    ".......HHWHhHHH.......",  # 2  beyaz tutam (W) kâkülden iner
    "......HHWHHHHhHH......",  # 3
    "....S.HHWHHHHHHH.S....",  # 4  kulak uçları
    ".....SHWHSSSSHHHS.....",  # 5
    "......HWSSSSSSHH......",  # 6  yüz
    ".....RHHSESSESHHR.....",  # 7  amber gözler, yaka uçları
    ".....RHHSSSSSsHHR.....",  # 8
    ".....RMHHSSKsHHMR.....",  # 9  çene
    ".....RMHHHssHHHMR.....",  # 10 boyun, yüksek yaka
    "....MRNNHDNNDHNNRM....",  # 11 omuzluk (N), boğazlık
    "....MNDDHNDD1HDDNM....",  # 12 göğüslük (D), sağda gölge (1)
    "....MCDDHNDD1HDDCM....",  # 13
    "....MCC.HDDD1H.CCM....",  # 14 kollar (C), saç tutamları göğüste (H)
    "....MCC.HDDD1H.CCM....",  # 15
    "....MCC.HDDD1H.CCM....",  # 16
    "....MDC..DD11..CDM....",  # 17 bilek zırhı (D)
    "....MNC..DDDD..CNM....",  # 18
    "....MDC.wwNNww.CDM....",  # 19 kemer, toka (N)
    "....MDD.DDCCDD.DDM....",  # 20 kalça zırhı
    "....MDD.D1CC1D.DDM....",  # 21
    "....MKS.DDCCDD.SKM....",  # 22 eller
    "....M...CCCCCC...M....",  # 23
    "....M...CC..CC...M....",  # 24
    "....ME..CC..CC...M....",  # 25 cursor rozeti (pelerinin sol altı)
    "....MEE.CCmmCC...M....",  # 26
    "....MMB.CCmmCC...M....",  # 27
    "....M...CCmmCC...M....",  # 28
    "....M...CCmmCC...M....",  # 29
    "....Mm..CCmmCC..mM....",  # 30 pelerin daralmaya başlar
    ".....Mm.CCmmCC.mM.....",  # 31
    ".....MmmNDmmNDmmM.....",  # 32 dizlikler (N)
    "......MmDDmmDDmM......",  # 33
    "......MmD1mmD1mM......",  # 34
    ".......MDDmmDDM.......",  # 35
    ".......MDDmmDDM.......",  # 36
    "........DDmmDD........",  # 37
    "........DDMMDD........",  # 38 pelerinin sivri ucu
    "........DD.MDD........",  # 39
    "........DD..DD........",  # 40
    ".......HHH..HHH.......",  # 41 botlar
    ".......HHH..HHH.......",  # 42
    "......................",  # 43
]
BLINK_ROW = (7, ".....RHHSLSSLSHHR.....")

# Sırttaki kılıcın tutulduğu el (sağ el, 22. satır) ve kılıcın yönü: kılıç eğik
# sırtta durur, kabza sağ elde, uç sol omzun üstünden çıkar (up_right'ın aynası).
IDLE_HAND = (15, 22)


# Saldırı (3 kare): iki elle tutulan kılıç. Kollar yanlardan kalkar (yerlerinde pelerin
# görünür), sol kol göğsün önünden geçip sağ elin yanına gelir. Baş ve yüz değişmez.
#   0 hazırlık: eller sağ omzun üstünde, kılıç başın arkasında, uç sol üstte
#   1 savurma : kollar öne uzanır, kılıç yatay (göğüs hizası); gövde 1 px eğilir
#   2 takip   : kollar öne-aşağı, kılıç 45° aşağıda; ucu zemine değer
# Ek pikseller (x, y, harf), gövde eğilmeden önceki satırlara göre.
ATTACK = [
    (0, [(7, 14, "C"), (8, 14, "C"), (9, 13, "C"), (10, 13, "C"), (11, 13, "C"), (12, 12, "C"),
         (13, 12, "C"), (14, 12, "C"), (15, 11, "C"), (16, 11, "D"), (17, 10, "S"),
         (16, 12, "C"), (17, 12, "C"), (17, 11, "D"), (18, 10, "S")]),
    (1, [(7, 16, "C"), (8, 16, "C"), (9, 16, "C"), (10, 16, "C"), (11, 16, "C"), (12, 16, "C"),
         (13, 16, "C"), (14, 16, "C"), (15, 16, "C"), (16, 16, "D"), (17, 16, "D"), (18, 16, "S"),
         (16, 13, "C"), (17, 14, "C"), (17, 15, "D"), (18, 15, "D"), (19, 16, "S")]),
    (1, [(7, 14, "C"), (8, 14, "C"), (9, 14, "C"), (10, 14, "C"), (11, 14, "C"), (12, 14, "C"),
         (13, 14, "C"), (14, 14, "C"), (15, 14, "C"), (16, 14, "D"), (17, 14, "S"),
         (16, 13, "C"), (17, 13, "D"), (18, 14, "S")]),
]
# Kılıcın tutma noktası (eğilme dahil) + yön + kılıç gövdenin arkasında mı (sağa bakarken).
# Hazırlıkta kılıç up_right'ın aynası (uç sol üstte) ve karakterin arkasında çizilir.
ATTACK_HAND = [(17, 10, "up_right", True), (19, 17, "right", False), (18, 15, "down_right", False)]


def _clear_arms(rows):
    """Kolları yanlardan kaldırır (14-22. satırlar): kolun yerinde pelerin (M dış, m iç)."""
    rows = [list(r) for r in rows]
    for y in range(14, 23):
        for x in (5, 16):
            rows[y][x] = "M"
        for x in (6, 15):
            rows[y][x] = "m"
        for x in (7, 14):
            if rows[y][x] == ".":
                rows[y][x] = "m"
    return ["".join(r) for r in rows]


def _attack_rows(bob, pts):
    rows = [list(r) for r in _clear_arms(IDLE)]
    for x, y, ch in pts:
        rows[y][x] = ch
    rows = ["".join(r) for r in rows]
    return _breath(rows) if bob else rows


def _breath(rows):
    """Nefes karesi: baş ve gövdenin üstü (0-19) 1 px aşağı iner; 20. satır düşer."""
    return [rows[0]] + rows[0:20] + rows[21:]


def _blink(rows):
    rows = list(rows)
    i, r = BLINK_ROW
    rows[i] = r
    return rows


@lru_cache(maxsize=None)
def _frames_cached(p_items, facing):
    p = dict(p_items)
    mk = lambda rows: outline(from_rows(rows, p, (W, H)), p["bg0"])
    out = {"idle": [mk(IDLE), mk(_breath(IDLE))], "blink": [mk(_blink(IDLE))],
           "attack": [mk(_attack_rows(b, pts)) for b, pts in ATTACK]}
    if facing == "left":
        out = {k: [flip(f) for f in v] for k, v in out.items()}
    return out


def knight_frames(p, facing="right"):
    """{"idle": [2 kare], "blink": [1 kare], "attack": [3 kare]} RGBA. Palet + yön başına bir kez çizilir."""
    return _frames_cached(tuple(sorted(p.items())), facing)


def draw_knight(img, p, x, y, anim="idle", i=0, facing="right"):
    """(x, y) = sprite'ın sol üst köşesi. i: kare sırası."""
    seq = knight_frames(p, facing)[anim]
    f = seq[i % len(seq)]
    img.paste(f, (x, y), f)


def draw_knight_idle_sword(img, p, x, y, i=0, anim="idle"):
    """Duruş + sırtta iki el kılıcı: kılıç önce (arkada) çizilir, sonra karakter.
    Kabza sağ eldedir; bıçak gövdenin arkasından geçip sol omzun üstünden çıkar."""
    from .greatsword import draw_greatsword
    hx, hy = IDLE_HAND
    bob = 1 if (anim == "idle" and i % 2 == 1) else 0
    draw_greatsword(img, p, x + hx, y + hy + bob, "up_right", facing="left")
    draw_knight(img, p, x, y, anim, i)


def draw_knight_attack(img, p, x, y, phase, facing="right", sword=True):
    """Saldırı karesi + iki elle tutulan kılıç. phase: 0 hazırlık, 1 savurma, 2 takip.
    (x, y) = sprite'ın sol üst köşesi. Dönen değer: kılıcın kutusu (yoksa None)."""
    from .greatsword import draw_greatsword
    f = knight_frames(p, facing)["attack"][phase]
    hx, hy, pose, behind = ATTACK_HAND[phase]
    sword_facing = "left" if behind else "right"         # hazırlıkta uç sola (aynalı)
    if facing == "left":
        hx = W - 1 - hx
        sword_facing = "right" if sword_facing == "left" else "left"
    box = None
    if sword and behind:
        box = draw_greatsword(img, p, x + hx, y + hy, pose, sword_facing)
    img.paste(f, (x, y), f)
    if sword and not behind:
        box = draw_greatsword(img, p, x + hx, y + hy, pose, sword_facing)
    return box
