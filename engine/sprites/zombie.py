# Kod MIT lisanslıdır. Bu dosyadaki düşman tasarımı (zombi), Gwynbleiddev adı ve kanal
# markası MIT kapsamı dışındadır, tüm hakları saklıdır (TRADEMARK.md).
"""Zombi: zayıf, insan siluetli düşman (video 004). 20x40, sağa bakar.

1x'te tek bakışta okunsun diye parçalar ayrı: baş ve ince boyun, dar omuzlar, öne uzanmış
ince kollar (klasik zombi duruşu), iki ayrı ince bacak, hafif kambur (baş gövdenin önünde).

Renkler (yalnızca palet rolleri): soluk ölü ten moon, gölge ve çökük yanak bg2; seyrek koyu
saç bg1; gözler main2 + 1 px glow (amber değil: amber maskotun gözü); yırtık gömlek mid,
pantolon brown, belde bordo paçavra main / main_dk; kontur bg0. Yeşil yok; kan, yara yok.

Sprite parçalardan kurulur: bacaklar (sabit) + gövde (eğilme: satır satır kayar) + baş +
kollar. Pozlar yalnızca eğilmeyi, başın ve kolların yerini değiştirir:
  idle    2 kare: hafif sallanma (gövde ve baş 1 px öne-arkaya)
  hit     1 kare: vurulduğu yönün tersine (geriye) savrulmuş, baş geriye, kollar havada
  recover 1 kare: öne toparlanma, baş önde, kollar aşağı-öne
Ayak tabanı her karede FOOT_Y satırında; HITBOX sabit (titreme ve poz yalnızca çizimdir).

    draw_zombie(img, p, x, y, "idle", i, facing="left")
    pose = zombie_pose(t_after)        # donma bittikten sonraki kare: hit -> recover -> idle
"""
from functools import lru_cache
from PIL import Image
from .grid import stamp, outline, flip

W, H = 24, 42                   # tuval: geriye savrulma ve uzanan kollar için pay
FOOT_Y = 40                     # ayak tabanı
BODY_X = 6                      # gövdenin sol kenarı (duruşta)
HITBOX = (6, 2, 16, 40)         # sabit çarpışma kutusu (tuval koordinatı, sağa bakarken)

# Baş (7x8) + boyun; yüz sağda. Seyrek saç (1), çökük yanak (b), göz (R + G parıltı).
HEAD = [
    ".1.1.1.",
    "11NN1N.",
    "1NNNNNN",
    "1bNNNNN",
    "1bNRNRG",
    ".bNbNbN",
    ".bNNbbN",
    "..bNNN.",
]
NECK = ["bN", "bN"]

# Gövde (7 geniş): dar omuzlar, yırtık gömlek (D, kıvrım gölgesi b), yırtık etek.
# Bordo paçavra göğüste değil belde: göğüste kırmızı leke kan gibi okunuyordu.
TORSO = [
    "DDDDDDD",
    "DDDDDDD",
    "DbDDDDD",
    "DDbDDDD",
    "DDDDbDD",
    "DDDDDbD",
    "DDDDDDD",
    "D.DDD.D",
]
# Bacaklar: iki ayrı ince bacak, yırtık paça, çıplak incik (N), koyu ayak (b).
# Belde arkaya sarkan, ucu tırtıklı bordo paçavra (M, kıvrım m).
LEGS = [
    "MMMwww.",
    "MmMwww.",
    "Mm..ww.",
    "m.M.ww.",
    "ww..ww.",
    "ww..ww.",
    "ww..ww.",
    "ww..ww.",
    "ww..ww.",
    "w...w..",
    "Nb..Nb.",
    "Nb..Nb.",
    "Nb..Nb.",
    "bbb.bbb",
]

# Pozlar: gövde eğilmesi (üst satırın kayması, + öne), baş kayması (dx, dy),
# kollar: (omuzdan uç noktaya) ön kol ve arka kol uç noktaları (omza göre dx, dy).
POSES = {
    "idle": [dict(lean=1, head=(2, 0), front=(9, 0), back=(8, 2)),
             dict(lean=2, head=(3, 0), front=(9, 1), back=(8, 3))],
    "hit": [dict(lean=-4, head=(-4, -1), front=(4, -7), back=(2, -8))],
    "recover": [dict(lean=3, head=(4, 1), front=(7, 4), back=(6, 5))],
}
RECOVER_SEQ = [("hit", 3), ("recover", 4)]


def zombie_pose(t_after):
    """Donma bittikten t_after kare sonra hangi poz. t_after < 0 (donma sürüyor): 'hit'."""
    if t_after < 0:
        return "hit"
    for name, n in RECOVER_SEQ:
        if t_after < n:
            return name
        t_after -= n
    return "idle"


def _line(x0, y0, x1, y1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    return [(round(x0 + (x1 - x0) * t / n), round(y0 + (y1 - y0) * t / n)) for t in range(n + 1)]


def build(p, lean=1, head=(2, 0), front=(9, 0), back=(8, 2)):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    put = lambda x, y, r: (0 <= x < W and 0 <= y < H) and px.__setitem__((x, y), p[r] + (255,))
    legs_y = FOOT_Y - len(LEGS) + 1               # 27
    torso_y = legs_y - len(TORSO)                 # 19
    # gövde satır satır kayar: alt satır 0, üst satır 'lean'
    def shift(i):
        return round(lean * (len(TORSO) - 1 - i) / (len(TORSO) - 1))
    sh_x = BODY_X + shift(0)                      # omuz satırının sol kenarı
    shoulder = (sh_x + 5, torso_y + 1)            # kolun çıktığı yer (öndeki omuz)
    # arka kol (gövdenin arkasında, gölgede): kol mid kumaş, el bg2 ten gölgesi
    bx, by = shoulder[0] + back[0], shoulder[1] + 1 + back[1]
    for i, (x, y) in enumerate(_line(shoulder[0] - 1, shoulder[1] + 1, bx, by)):
        put(x, y, "bg2" if i > 3 else "mid")
    stamp(img, LEGS, p, BODY_X, legs_y)
    for i, row in enumerate(TORSO):
        stamp(img, [row], p, BODY_X + shift(i), torso_y + i)
    # boyun + baş (baş gövdenin önünde: kambur)
    hx = sh_x + head[0]
    hy = torso_y - len(HEAD) - len(NECK) + 1 + head[1]
    stamp(img, NECK, p, sh_x + 3 + (head[0] - 2) // 2, torso_y - len(NECK))
    stamp(img, HEAD, p, hx, hy)
    # ön kol: omuzdan uca; üst kol mid (yırtık kol), ön kol ve el moon
    fx, fy = shoulder[0] + front[0], shoulder[1] + front[1]
    for i, (x, y) in enumerate(_line(shoulder[0], shoulder[1], fx, fy)):
        put(x, y, "mid" if i < 3 else "moon")
        if i >= 3:
            put(x, y + 1, "bg2")                  # kolun alt gölgesi: 2 px kalın, okunur
    put(fx + (1 if front[1] <= 2 else 0), fy + (1 if front[1] > 2 else 0), "moon")   # parmaklar
    return outline(img, p["bg0"])


@lru_cache(maxsize=None)
def _frames_cached(p_items, facing):
    p = dict(p_items)
    out = {k: [build(p, **spec) for spec in v] for k, v in POSES.items()}
    if facing == "left":
        out = {k: [flip(f) for f in v] for k, v in out.items()}
    return out


def zombie_frames(p, facing="right"):
    """{"idle": [2], "hit": [1], "recover": [1]} RGBA (24x42 tuval)."""
    return _frames_cached(tuple(sorted(p.items())), facing)


def hitbox(x, y, facing="right"):
    """Tuvali (x, y)'ye çizilmiş zombinin sabit çarpışma kutusu (sahne koordinatı)."""
    x0, y0, x1, y1 = HITBOX
    if facing == "left":
        x0, x1 = W - 1 - x1, W - 1 - x0
    return (x + x0, y + y0, x + x1, y + y1)


def draw_zombie(img, p, x, y, pose="idle", i=0, facing="right", shake=(0, 0)):
    """(x, y) = tuvalin sol üstü (ayak tabanı y + FOOT_Y). shake: yalnızca çizim kayması."""
    seq = zombie_frames(p, facing)[pose]
    f = seq[i % len(seq)]
    img.paste(f, (x + shake[0], y + shake[1]), f)
