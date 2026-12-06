"""hit_stop: vuruşta donma (hit stop / hitlag) yardımcısı.

FİKİR: Kılıç düşmana değdiği anda oyun birkaç kare durur. Vuran da vurulan da o karede
asılı kalır; vurulan titrer, ekran hafif sarsılır, kısa bir flaş patlar, ses 'güm' der
ve müzik o anlık susar. Göz bu küçük durmayı tek tek fark etmez ama vuruş 'ağır' hissedilir.

SÜRELER (30 fps çıktı): hafif 4, orta 6, ağır 8 kare = 60 fps'te 8 / 12 / 16 kare
(Capcom'un örnek değerleri; videodaki oyun temsilidir).

TEK KAYNAK: Vuruşlar cue listesinde 'hit' cue'larıdır (hit_cue ile yazılır). Ses tarafı
aynı cue'dan vuruş sesini (sfx.hit_impact) ve müzik susmasını (data['mute']) alır;
görüntü tarafı HitStop.from_cues(CUES) ile aynı listeyi okur.

    CUES = Cues([..., hit_cue(B(5, 3), "heavy"), ...])
    HS = HitStop.from_cues(CUES)
    g = HS.game_frame(f)            # oyun saati: donma karelerinde ilerlemez
    dx, dy = HS.shake(f)            # vurulanın çizim kayması (hitbox sabit!)
    sx, sy = HS.screen(f)           # ekran sarsıntısı
    k = HS.flash(f)                 # flaş gücü (0, 0.5, 1)

TİTREME SADECE ÇİZİMİ KAYDIRIR: Çarpışma kutusu (hitbox) yerinde kalır; oyun mantığı
titremeden etkilenmez. Bu yüzden shake() bir çizim ofsetidir, konum değildir.
"""
import math
from dataclasses import dataclass
import numpy as np
from PIL import Image
from .pixelkit import BAYER4, text_width, draw_text
from .safe_zone import tracked
from .audio.cues import cue
from .audio import sfx

FRAMES = {"light": 4, "medium": 6, "heavy": 8}       # donma (30 fps kare)
FRAMES_60 = {k: v * 2 for k, v in FRAMES.items()}    # 60 fps karşılığı: 8 / 12 / 16
SHAKE = {"light": 1, "medium": 2, "heavy": 3}        # vurulanın titreme genliği (oyun pikseli)
SCREEN = {"light": 0, "medium": 1, "heavy": 2}       # ekran sarsıntısı genliği (oyun pikseli)
GAIN = {"light": 0.7, "medium": 0.85, "heavy": 1.0}  # vuruş sesinin kazancı (ağırlaştıkça yüksek)

# ekran sarsıntısı deseni: büyük başlar, birkaç karede söner (rastgele değil: her render aynı)
_SCREEN_PATTERN = [(1.0, 0.5), (-1.0, -0.5), (0.5, -0.5), (-0.5, 0.5), (0.5, 0.0), (0.0, 0.0)]


@dataclass
class Hit:
    frame: int            # çarpma karesi
    frames: int           # donma süresi (kare); 0 = donma yok
    weight: str = "medium"
    air: bool = False     # havada: titreme dikey; yerde: yatay
    shake_amp: int = None
    screen_amp: int = None
    slow: int = 1         # ağır çekim gösterimi: titreme ve sarsıntı 'slow' karede bir adım atar

    def amp(self):
        return SHAKE[self.weight] if self.shake_amp is None else self.shake_amp

    def scr(self):
        return SCREEN[self.weight] if self.screen_amp is None else self.screen_amp


def hit_cue(frame, weight="medium", frames=None, air=False, sound="auto", gain=None, pan=0.0,
            mute=None, mute_buses=("music",), shake_amp=None, screen_amp=None, slow=1,
            material="metal", **data):
    """Bir vuruş cue'su. frames: donma (varsayılan ağırlığa göre 4/6/8). sound="auto":
    sfx.hit_impact(weight); None: sessiz vuruş. mute: müziğin kaç kare susacağı
    (varsayılan = donma süresi; 0 = susmaz). slow: ağır çekim gösterimi (ör. 8 kare donma
    64 karede gösterilir: frames=64, slow=8); titreme her 'slow' karede bir adım atar.
    material: "metal" (kılıç çatırtısı) ya da "flesh" (ete vuruş: tok 'güm', tıngırtı yok)."""
    frames = FRAMES[weight] if frames is None else frames
    gain = GAIN[weight] if gain is None else gain
    if sound == "auto":
        sound = lambda w=weight, m=material: sfx.hit_impact(w, material=m)
    return cue(frame, "hit", sound=sound, gain=gain, pan=pan, weight=weight, frames=frames, air=air,
               mute=frames if mute is None else mute, mute_buses=tuple(mute_buses),
               shake_amp=shake_amp, screen_amp=screen_amp, slow=slow, **data)


class HitStop:
    def __init__(self, hits):
        self.hits = sorted(hits, key=lambda h: h.frame)

    @classmethod
    def from_cues(cls, cues, kind="hit"):
        return cls([Hit(c.frame, c["frames"], c["weight"], c.data.get("air", False),
                        c.data.get("shake_amp"), c.data.get("screen_amp"), c.data.get("slow", 1))
                    for c in cues if c.kind == kind])

    # ------------------------------------------------ zaman
    def active(self, f):
        """f karesi bir donmanın içindeyse (Hit, donma yaşı 0..frames-1), değilse (None, None)."""
        for h in self.hits:
            if 0 <= f - h.frame < h.frames:
                return h, f - h.frame
        return None, None

    def last(self, f):
        """f'ye kadar (dahil) son vuruş ve ondan beri geçen kare; hiç yoksa (None, 10**9)."""
        hit = None
        for h in self.hits:
            if h.frame <= f:
                hit = h
        return (hit, f - hit.frame) if hit else (None, 10 ** 9)

    def frozen(self, f):
        return self.active(f)[0] is not None

    def game_frame(self, f):
        """Oyun saati: video karesinden, o ana kadar donmada geçen kareler çıkarılır.
        Çarpma karesi (h) ve sonraki 'frames' kare aynı oyun anını gösterir."""
        lost = sum(min(max(0, f - h.frame), h.frames) for h in self.hits if h.frame < f)
        return f - lost

    def clock(self, n, rate=None):
        """n karelik oyun saati dizisi (float). Donma karelerinde ilerlemez; rate(f) verilirse
        (ör. ağır çekimde 0.25) o hızla ilerler. Animasyonlar bunu okursa donma ve ağır
        çekim her şeye (kanat çırpma, yıldızlar...) aynı anda uygulanır."""
        out, g = np.zeros(n), 0.0
        for f in range(n):
            out[f] = g
            g += 0.0 if self.frozen(f) else (rate(f) if rate else 1.0)
        return out

    def _eff(self, f):
        """(Hit, etkin yaş, etkin süre): ağır çekimde yaş ve süre 'slow'a bölünür."""
        h, age = self.active(f)
        if h is None:
            return None, None, None
        return h, age // h.slow, max(1, h.frames // h.slow)

    # ------------------------------------------------ görüntü
    def shake(self, f):
        """Vurulanın çizim kayması (dx, dy). Büyük başlar, donma boyunca küçülür, her kare
        yön değiştirir. Yerde yatay, havada dikey. Hitbox'a UYGULANMAZ."""
        h, age, n = self._eff(f)
        if h is None or h.amp() <= 0:
            return 0, 0
        a = max(1, math.ceil(h.amp() * (n - age) / n))
        s = 1 if age % 2 == 0 else -1
        return (0, a * s) if h.air else (a * s, 0)

    def screen(self, f):
        """Ekran sarsıntısı (dx, dy): donmanın ilk karelerinde, ağırlığa göre."""
        h, age, n = self._eff(f)
        if h is None or h.scr() <= 0 or age >= len(_SCREEN_PATTERN):
            return 0, 0
        ax, ay = _SCREEN_PATTERN[age]
        return int(round(ax * h.scr())), int(round(ay * h.scr()))

    def flash(self, f):
        """Flaş gücü: çarpma karesinde 1, sonrakinde 0.5, sonra 0 (en fazla 2 parlak kare;
        ağır çekimde de video karesiyle sayılır, BRAND kuralı)."""
        h, age = self.active(f)
        if h is None:
            return 0.0
        return {0: 1.0, 1: 0.5}.get(age, 0.0)


# ---------------------------------------------------------------- ÇİZİM YARDIMCILARI
def flash_sprite(sprite, p, k, role="light"):
    """Sprite'ın dolu piksellerinin k kadarını (Bayer eşiğiyle) 'role' rengine boyar;
    kontur (bg0) korunur. k=1: tamamen beyaz siluet (vuruş flaşı). Sadece palet rengi."""
    if k <= 0:
        return sprite
    a = np.array(sprite.convert("RGBA"))
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    solid = a[:, :, 3] > 0
    edge = np.all(a[:, :, :3] == np.array(p["bg0"]), axis=-1)
    m = solid & ~edge & (BAYER4[yy % 4, xx % 4] < k)
    a[m, :3] = p[role]
    return Image.fromarray(a)


def impact_flash(img, p, center, k, radius=18, role="glow"):
    """Çarpma noktasında sınırlı, dither'lı parlama (tam ekran beyaz yok). k: 0-1."""
    if k <= 0:
        return img
    cx, cy = center
    arr = np.array(img)
    H, W = arr.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    rr = np.hypot(xx - cx, yy - cy) / radius
    m = (rr < 1) & (rr > 0.35) & (BAYER4[yy % 4, xx % 4] < 0.3 * k * (1 - rr))   # halka: merkez (vurulan) görünür kalır
    arr[m] = p[role]
    img.paste(Image.fromarray(arr))
    return img


@tracked("süre çubuğu")
def duration_bar(img, p, rect, value, max_value, label, fill="main2", ticks=True, label_w=None):
    """Hap biçiminde süre çubuğu: solda etiket, sağda 'value / max_value' kadar dolan
    hücreli çubuk (her hücre bir kare). rect = (x0, y0, x1, y1), yüksekliği 21 önerilir.
    Etiket light; dolgu 'fill' rolü (amber vermek ekrandaki tek amber olur).
    label_w: etiket alanının sabit genişliği (etiket değişince çubuk kaymasın)."""
    from .ui_v2 import pill_chip, rounded_panel
    x0, y0, x1, y1 = rect
    rounded_panel(img, p, rect, (y1 - y0 + 1) // 2, "bg0", "mid")
    draw_text(img, (x0 + 8, y0 + 1), label, p["light"], "title", 16)
    bx0 = x0 + 8 + (label_w or text_width(label, "title", 16)) + 6
    bx1, by0, by1 = x1 - 8, y0 + 7, y1 - 7
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    d.rectangle((bx0, by0, bx1, by1), fill=p["night"], outline=p["mid"])
    inner = bx1 - bx0 - 1
    n = max(0, min(value, max_value))
    if n:
        x = bx0 + 1 + int(round(inner * n / max_value)) - 1
        d.rectangle((bx0 + 1, by0 + 1, max(bx0 + 1, x), by1 - 1), fill=p[fill])
    if ticks and max_value <= 20:                  # her kare bir hücre
        for i in range(1, max_value):
            tx = bx0 + 1 + int(round(inner * i / max_value))
            d.line((tx, by0 + 1, tx, by1 - 1), fill=p["bg0"])
    return rect


@tracked("kare sayacı")
def frame_counter(img, p, n, xy, prefix="KARE", fg="light", border="moon"):
    """'KARE 3' hap etiketi (ağır çekimde oyun karesini sayar). Kutuyu döndürür."""
    from .ui_v2 import pill_chip
    return pill_chip(img, p, xy[0], xy[1], f"{prefix} {n}", fg, "bg0", border)
