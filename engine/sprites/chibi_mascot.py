# Kod MIT lisanslıdır. Maskot karakteri (bu dosyadaki chibi tasarım dahil), Gwynbleiddev
# adı ve kanal markası MIT kapsamı dışındadır, tüm hakları saklıdır (TRADEMARK.md).
"""Chibi maskot: platform oyunu boyutunda (16x24) tam boy maskot, sağa bakar.

v3 büst sprite'ının (engine/mascot.py) küçük hali; büste dokunmaz. Korunan imzalar:
  uzun siyah saç (sırtta pelerinin üstüne iner), kâkülde beyaz tutam (W),
  amber gözler (E), yüksek sivri bordo yaka (R, başın iki yanında), pelerin (M/m),
  saçın arkasından sadece ucu görünen sivri kulak (sol üstte S), 1-2 px amber cursor rozeti.

Sprite üç parçadan kurulur: baş (12 satır) + gövde (7 satır) + bacaklar (zemine kadar).
Kareler bu parçaların kaydırılması ve bacak/pelerin ızgaralarının değişmesiyle oluşur:
  bob  : üst gövdenin dikey kayması (koşarken yükselip alçalma, inişte ezilme)
  legs : ayak tabanı her zaman 22. satırda; ızgara aşağıdan yukarı yerleşir
Böylece baş ve yüz bütün karelerde birebir aynı kalır (karakter "titremez").

Kullanım:
    frames = chibi_frames(p)            # {"idle": [img, img], "run": [6 img], ...}
    img.paste(f, (x, y), f)             # RGBA, alfa maske olarak
"""
from functools import lru_cache
from PIL import Image
from .grid import stamp, outline, flip

W, H = 16, 24
FOOT_Y = 22   # ayak tabanı satırı; 23. satır kontura kalır

# Baş (v3 gibi önden): kulak uçları saçın iki yanından yukarı-dışa çıkar (1,4)(14,4),
# beyaz tutam siyah saçın içinde soldan iner, iki amber göz (üstte glow parıltısı),
# sivri bordo yaka uçları başın iki yanında 7. satırdan yükselir.
HEAD = [
    "......HHHH......",
    "....HHHHHHHH....",
    "...HHHWHHhHHH...",
    "...HHHWHHHHHHH..",
    ".S.HHWHHHHHHHHS.",
    "..SHHWHSHHSHHS..",
    "...HHSSSSSSSHH..",
    "..RHHSGSSSGSHHR.",
    "..RHHSESSSESHHR.",
    "..RHHSSSKSSsHHR.",
    "..RRHHsSSSssHRR.",
    "..RRHHHssssHHRR.",
]
HEAD_BLINK = {7: "..RHHSSSSSSSHHR.", 8: "..RHHSLSSSLSHHR."}

# Gövde: pelerin (M, kenarlar m), ortada tunik (C, c), omuzlara düşen saç tutamları,
# pelerinin sol altında cursor rozeti: amber (E) + siyah kuyruk (B).
TORSO = [
    "..mMHHMCcMHHMm..",
    "..mMHHMCcMHHMm..",
    "..mMMHMCcMHMMm..",
    "..mMEMMCcMMMMm..",
    "..mmBMMCcMMMmm..",
    "..mmMMMCcMMMmm..",
    "...mmMMMMMMmm...",
]

# Bacaklar: arka bacak C, ön bacak c, botlar H. Son satır her zaman FOOT_Y'ye oturur.
LEGS = {
    "stand":   ["......CC.cc.....",
                "......CC.cc.....",
                "......DDD.DDD..."],
    "crouch":  ["......CC.cc.....",
                "......DDD.DDD..."],
    "contact": [".....CC..cc.....",
                "....CC....cc....",
                "...DD......DDD.."],
    "pass":    ["......CCcc......",
                "......CC.cc.....",
                ".....CC...DDD...",
                "....DD.........."],
    "reach":   ["......CCcc......",
                ".....CC...cc....",
                "....CC.....DDD..",
                "...DD..........."],
    "tuck":    ["......CCcc......",
                "......CC.cc.....",
                "......DD..DDD...",
                "................"],
    "tuck2":   ["......CCcc......",
                ".....DDD.DDD....",
                "................",
                "................"],
    "dangle":  ["......CC.cc.....",
                "......CC.cc.....",
                "......CC.cc.....",
                "......DD.DDD...."],
    "squash":  [".....CC..cc.....",
                "....DDD..DDDD..."],
}


def _swap_legs(rows):
    """Arka ve ön bacağın rengini değiştirir: koşunun ikinci yarısı (diğer bacak öne geçer)."""
    return [r.translate(str.maketrans("Cc", "cC")) for r in rows]


# Pelerinin arkaya savrulan ek pikselleri: (x, y, harf) listeleri, y mutlak satır.
FLARE = {
    "run_a": [(1, 16, "m"), (1, 17, "m"), (1, 18, "m"), (2, 19, "m")],
    "run_b": [(1, 15, "m"), (1, 16, "m"), (0, 17, "m"), (1, 17, "m"), (1, 18, "m")],
    "run_c": [(1, 17, "m"), (1, 18, "m"), (1, 19, "m")],
    "rise":  [(2, 20, "m"), (3, 20, "m"), (3, 21, "m")],         # yukarı çıkarken pelerin aşağıda kalır
    "apex":  [(1, 16, "m"), (14, 17, "m"), (1, 17, "m")],
    "fall":  [(1, 12, "m"), (1, 13, "m"), (2, 12, "M"), (1, 14, "m"), (0, 13, "m")],  # düşerken yukarı savrulur
}

# Kare tanımları: (bob, bacak ızgarası, gövdeden atılacak satır, pelerin, göz kırp)
FRAMES = {
    "idle":      [(0, "stand", None, None, False), (1, "crouch", None, None, False)],
    "run":       [(0, "contact", None, "run_a", False), (-1, "pass", None, "run_b", False),
                  (-1, "reach", None, "run_c", False), (0, "contact*", None, "run_a", False),
                  (-1, "pass*", None, "run_b", False), (-1, "reach*", None, "run_c", False)],
    "jump_up":   [(-1, "tuck", None, "rise", False)],
    "jump_apex": [(-1, "tuck2", None, "apex", False)],
    "fall":      [(-1, "dangle", None, "fall", False)],
    "land":      [(2, "squash", 3, None, False)],
    "blink":     [(0, "stand", None, None, True)],
}

# Omuz silkme (2 kare): ellerin ve kolların ek pikselleri (x, y, harf), y mutlak satır.
# 0: kollar yanda, eller aşağıda; 1: omuzlar 1 px kalkar, eller avuç yukarı omuz hizasında,
# gözler kapalı ("bilmem ki"). Mevcut karelere dokunmaz; ayrı anahtar ("shrug").
SHRUG = [
    (0, "stand", False, [(1, 16, "m"), (1, 17, "S"), (14, 16, "m"), (14, 17, "S")]),
    (-1, "dangle", True, [(1, 15, "m"), (1, 14, "S"), (1, 13, "S"),
                          (14, 15, "m"), (14, 14, "S"), (14, 13, "S")]),
]


# Saldırı (3 kare): hazırlık, savurma, takip. Ek pikseller (x, y, harf) ve elin konumu
# + kılıcın yönü (engine/sprites/sword.py). Baş ve yüz değişmez (imzalar korunur: beyaz tutam,
# amber gözler, bordo yaka); sadece kol, bacak ve gövdenin eğilmesi (bob) değişir.
#   0 hazırlık: kol arkada yukarıda, kılıç dik; ağırlık arka ayakta (dik duruş)
#   1 savurma : kol öne uzanır, kılıç yatay; öne adım (contact), gövde 1 px eğilir
#   2 takip   : kol aşağı-öne, kılıç 45° aşağıda; adım sürer
ATTACK = [
    (0, "stand", False, [(2, 13, "m"), (1, 12, "m"), (1, 11, "S")]),
    (1, "contact", False, [(13, 14, "m"), (14, 14, "m"), (14, 15, "S")]),
    (1, "contact", False, [(13, 15, "m"), (14, 16, "m"), (14, 17, "S")]),
]
ATTACK_HAND = [(1, 11, "up"), (14, 15, "right"), (14, 17, "down_right")]   # sağa bakarken


def build(p, bob=0, legs="stand", skip=None, flare=None, blink=False, extra=None):
    """Tek kare: parçaları yerleştir, sonra bg0 ile kontur çek."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    head = list(HEAD)
    if blink:
        for i, row in HEAD_BLINK.items():
            head[i] = row
    torso = [r for i, r in enumerate(TORSO) if i != skip]
    swap = legs.endswith("*")
    leg_rows = LEGS[legs.rstrip("*")]
    if swap:
        leg_rows = _swap_legs(leg_rows)
    hy = 1 + bob
    ty = hy + len(head)
    ly = FOOT_Y - len(leg_rows) + 1
    assert ly <= ty + len(torso), f"{legs}: bacaklar gövdeye yetişmiyor (boşluk kalır)"
    stamp(img, leg_rows, p, 0, ly)        # önce bacaklar: gövde üstlerine biner
    stamp(img, torso, p, 0, ty)
    stamp(img, head, p, 0, hy)
    for x, y, ch in FLARE.get(flare, []):
        stamp(img, [ch], p, x, y + (bob if y < 15 else 0))
    for x, y, ch in extra or []:          # ek pikseller (omuz silkme kolları)
        stamp(img, [ch], p, x, y)
    return outline(img, p["bg0"])


@lru_cache(maxsize=None)
def _frames_cached(p_items, facing):
    p = dict(p_items)
    out = {name: [build(p, b, l, s, f, bl) for b, l, s, f, bl in specs]
           for name, specs in FRAMES.items()}
    out["shrug"] = [build(p, b, l, None, None, bl, ex) for b, l, bl, ex in SHRUG]
    out["attack"] = [build(p, b, l, None, None, bl, ex) for b, l, bl, ex in ATTACK]
    if facing == "left":
        out = {k: [flip(f) for f in v] for k, v in out.items()}
    return out


def chibi_frames(p, facing="right"):
    """Bütün kareler: {"idle": [2], "run": [6], "jump_up": [1], "jump_apex": [1],
    "fall": [1], "land": [1], "blink": [1], "shrug": [2], "attack": [3]}. facing="left" aynalanmış kopyaları verir.
    Palet + yön başına bir kez çizilir (cache); 900 karelik videoda tekrar çizilmez."""
    return _frames_cached(tuple(sorted(p.items())), facing)


def draw_chibi(img, p, x, y, anim="idle", i=0, facing="right"):
    """(x, y) = sprite'ın sol üst köşesi. i: kare sırası (animasyon uzunluğuna göre döner)."""
    seq = chibi_frames(p, facing)[anim]
    f = seq[i % len(seq)]
    img.paste(f, (x, y), f)


def draw_attack(img, p, x, y, phase, facing="right", sword=True):
    """Saldırı karesi + elindeki kılıç. phase: 0 hazırlık, 1 savurma, 2 takip.
    (x, y) = sprite'ın sol üst köşesi. Kılıç sprite'ın arkasında (hazırlık) ya da önünde çizilir."""
    from .sword import draw_sword
    f = chibi_frames(p, facing)["attack"][phase]
    hx, hy, pose = ATTACK_HAND[phase]
    if facing == "left":
        hx = W - 1 - hx
    if sword and phase == 0:
        draw_sword(img, p, x + hx, y + hy, pose, facing)
    img.paste(f, (x, y), f)
    if sword and phase > 0:
        draw_sword(img, p, x + hx, y + hy, pose, facing)
