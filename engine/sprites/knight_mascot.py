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

Bu adımda yalnızca duruş: idle (2 kare nefes) + blink. Saldırı pozları sonra.

    frames = knight_frames(p)                    # {"idle": [2], "blink": [1]}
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
    out = {"idle": [mk(IDLE), mk(_breath(IDLE))], "blink": [mk(_blink(IDLE))]}
    if facing == "left":
        out = {k: [flip(f) for f in v] for k, v in out.items()}
    return out


def knight_frames(p, facing="right"):
    """{"idle": [2 kare], "blink": [1 kare]} RGBA. Palet + yön başına bir kez çizilir."""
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
