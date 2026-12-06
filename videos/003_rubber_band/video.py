"""Video 003: "Arkandaki Rakibi Oyun İtiyor" (rubber band yapay zekâsı). 62 sn, 9:16.

120 BPM, 30 fps: vuruş = 15 kare, ölçü = 60 kare, 31 ölçü = 1860 kare.
Görüntü ve ses TEK cue listesinden (CUES). Akış ve kaynaklar: script.md.
Stil v2 + yerleşim v2; render her zaman --strict-safe.

Kullanım:
  python videos/003_rubber_band/video.py --audio      # sadece ses: output/003_rubber_band/mix.wav (+ stem'ler)
  python videos/003_rubber_band/video.py --strict-safe --tag v2   # yeni render, eskisinin üstüne yazmaz
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
from engine.audio import *
from engine.audio import fx
from engine.audio.synth import samples, pulse, sine, triangle, noise, adsr, decay, drive, fade, lowpass
from engine.pixelkit import output_path

VIDEO_ID = Path(__file__).resolve().parent.name
COVER_TITLE = "RUBBER BAND"             # tools/cover.py kapak başlığı
FPS = 30
BARS = 31
TOTAL = bar(BARS)                       # 1860


def B(n, b=1):
    """Tablodaki ölçü n (1'den başlar), vuruş b (1-4) -> kare."""
    return bar(n - 1) + beat(b - 1)


# ---------------------------------------------------------------- MÜZİK
def _chord(i):
    if i < 10:
        return PROGRESSION[i % 4]
    if i == 29:
        return "Dm"                      # kapanış: Dm'ye çözülür
    if i == 30:
        return "A"                       # son ölçü A: başa sarınca ilk ölçünün Dm'sine bağlanır
    return PROGRESSION[(i - 10) % 4]     # 11. ölçüde (rubber twang) ilerleme Dm'den yeniden başlar


SILENT = dict(play=())                   # o ölçüde müzik yok
DROP = dict(play=("tick",))              # müzik düşer: sadece tik
LEVELS = (
    ["full", "full", "thin", "thin", "thin", "build", "build", "thin", "thin", "fill10",
     "full", "full", "full", "full-arp", "full-arp", "full", "full", "thin", "thin", "full",
     "full", "full", "full", "drop", "drop", "thin", "silent", "silent", "full", "full", "thin"]
)
assert len(LEVELS) == BARS


def song_bars():
    out = []
    for i, lv in enumerate(LEVELS):
        ch = _chord(i)
        if lv == "fill10":   # 10. ölçü: 3. vuruş tam sessiz, 4. vuruşta snare dolgusu
            out.append(Bar("thin", ch, patterns={"kick": "x...x...........", "tick": "..x...x.........",
                                                  "snare": "............x.xx"}))
        elif lv == "full-arp":
            out.append(Bar("full", ch, mute=("arp",)))
        elif lv == "drop":
            out.append(Bar("thin", ch, **DROP))
        elif lv == "silent":
            out.append(Bar("thin", ch, **SILENT))
        else:
            out.append(Bar(lv, ch))
    return out


def music():
    x = Song(song_bars(), bpm=120).render(loop=True)
    spf_ = SPF
    x = fx.drop_beat(x, B(10, 3) * spf_, beat(1) * spf_, smooth=0.004)     # 1 vuruş tam sessizlik
    return x


# ---------------------------------------------------------------- VİDEOYA ÖZEL SESLER
def tension_note(seconds=3.6, midi=57):
    """Gerilim notası: tek tutulan A (harmonik minörün 5. derecesi), yavaş açılan,
    hafif titreyen dar pulse + bir oktav alttan üçgen."""
    n = samples(seconds)
    t = np.arange(n) / SR
    f = midi_to_hz(midi) * (1 + 0.004 * np.sin(2 * np.pi * 5.5 * t))
    x = pulse(f, n, 0.125) * 0.5 + triangle(f / 2, n) * 0.5
    trem = 0.75 + 0.25 * np.sin(2 * np.pi * 3 * t)
    return fade(x * trem * adsr(n, 0.6, 0.2, 0.8, 0.8), 0.01, 0.05) * 0.7


def rocket_chord():
    """Roket: büyük Dm akoru vuruşu (bas + akor + kick), kısa sönüm."""
    n = samples(1.2)
    x = np.zeros(n)
    for m in (50, 57, 62, 65, 69, 74):
        x += pulse(midi_to_hz(m), n, 0.25) * decay(n, 0.35) * 0.25
    nk = samples(0.3)
    x[:nk] += drive(sine(np.geomspace(140, 40, nk), nk), 3.0) * decay(nk, 0.08)
    return fade(x / np.max(np.abs(x)) * 0.7, 0.001, 0.05)


def question_blip():
    """Soru: iki blip, ikincisi yukarı (Türkçe soru tonlaması gibi)."""
    a, b = sfx.blip(660), sfx.blip(990)
    gap = np.zeros(samples(0.08))
    return np.concatenate([a, gap, b])


def pad(seconds=4.0):
    """Hafif pad: Dm akoru, üçgen dalga, yavaş açılış ve kapanış (sessizliğin altında)."""
    n = samples(seconds)
    x = sum(triangle(midi_to_hz(m), n) for m in (62, 65, 69)) / 3
    return fade(lowpass(x, 1800) * adsr(n, 1.0, 0.3, 0.8, 1.2) * 0.5, 0.01, 0.05)


# ---------------------------------------------------------------- CUE LİSTESİ
def T(frame, text):
    return cue(frame, "text", sound=None, text=text)


def intro_sfx(f0, skip=0, end=120):
    """İntro sesleri (ölçü 1-2 ve 29'da tekrar): oyuncunun sabit motoru, arkadan gelen
    rakibin tizleşen motoru, uçarken ıslık, geçerken whoosh. Motorlar 'end' karesine kadar
    sürer. skip: tekrarda intronun ilk 'skip' karesi atlanır (motorlar oradan başlar).
    end: motorların susacağı kare (f0'a göre); introda 3. ölçüye kadar sürer, durmaz."""
    sec_ = (end - skip) / FPS
    return [
        cue(f0 + skip, "engine_player", sound=lambda: sfx.engine_loop(1.0, sec_), gain=0.35, pan=0.1),
        cue(f0 + skip, "engine_rival", sound=lambda: sfx.engine_loop((1.1 + 1.5 * skip / 90, 2.6), sec_, base=62, seed=47),
            gain=0.45, pan=-0.3),
        cue(f0 + 40, "whistle", gain=0.5, pan=-0.2),
        cue(f0 + 68, "whoosh_pass", gain=0.9, pan=0.2),
    ]


CUES = Cues([
    cue(0, "music", sound=music, bus="music"),
    # 1-2: intro
    *intro_sfx(0),
    T(0, "Yarış oyunu oynarken hiç..."),
    T(B(1, 3), "...arkandaki bir rakip uçarak sana yetişti mi?"),
    T(B(2, 3), "Tesadüf değil."),
    cue(B(2, 3), "glow", sound=None),                 # gizli lastik bir an parlar (video akmaya devam eder)
    # 3: yukarıdan bakış
    T(B(3), "Gel, yukarıdan bakalım."),
    cue(B(3), "camera_up", sound="whoosh_pass", gain=0.6),
    # 4-5
    T(B(4), "Diyelim ki öne geçtin."),
    T(B(5), "Aranızda görünmez bir lastik var."),
    cue(B(5), "stretch_creak", gain=0.35),
    # 6-7
    T(B(6), "Açıldıkça lastik geriliyor..."),
    T(B(7), "...ve rakibi sana doğru çekiyor."),
    cue(B(6), "stretch_creak", sound=lambda: sfx.stretch_creak(1.8), gain=0.6),
    cue(B(6, 3), "engine_rival", sound=lambda: sfx.engine_loop((1.2, 2.4), 3.4, base=62, seed=47), gain=0.4, pan=-0.3),
    # 8-9
    T(B(8), "Geride kalınca tersi oluyor."),
    T(B(9), "Lastik gevşiyor, rakip yavaşlıyor."),
    cue(B(8), "boing", gain=0.8),
    cue(B(8, 2), "engine_rival", sound=lambda: sfx.engine_loop((2.2, 0.9), 3.0, base=62, seed=47), gain=0.4, pan=-0.3),
    # 10: adı
    T(B(10), "Bunun bir adı var:"),
    cue(B(10), "focus", sound=None),
    cue(B(10, 3), "silence", sound=None),
    # 11: RUBBER BAND
    cue(B(11), "title", sound="rubber_twang", gain=1.0, lines=("RUBBER", "BAND")),
    T(B(11), "Türkçesi: lastik bant."),
    # 12-13: patent
    cue(B(12), "chapter", sound=None, number=1, text="PATENT"),
    T(B(12), "Bu bir oyuncu teorisi değil."),
    T(B(13), "Nintendo 2007'de bunun patentini aldı."),
    cue(B(13, 2), "stamp", gain=0.9),
    # 14-15: gizli hedefler
    T(B(14), "Oyun her rakibe gizlice bir sıra biçiyor."),
    T(B(15), "Kimi birinci olacak, kimi beşinci."),
    cue(B(14, 2), "target", sound=lambda: sfx.blip(880), gain=0.5, label="HEDEF: 1"),
    cue(B(14, 3), "target", sound=lambda: sfx.blip(988), gain=0.5, label="HEDEF: 2"),
    cue(B(14, 4), "target", sound=lambda: sfx.blip(1175), gain=0.5, label="HEDEF: 5"),
    # 16-17: önündeyse yavaş, gerisindeyse hızlı
    T(B(16), "Hedefin önündeyse yavaşlıyor."),
    T(B(17), "Gerisindeyse gazı köklüyor."),
    cue(B(16), "engine_slow", sound=lambda: sfx.engine_loop((1.8, 0.8), 1.9, base=62, seed=48), gain=0.45, pan=-0.2),
    cue(B(17), "engine_fast", sound=lambda: sfx.engine_loop((0.9, 2.4), 1.9, base=62, seed=49), gain=0.45, pan=0.2),
    # 18-19: baş rakip
    T(B(18), "İki rakibe hep ilk iki sıra verilir."),
    T(B(19), "Yani peşinde hep bir baş rakip var."),
    cue(B(18), "tension", sound=lambda: tension_note(3.8), gain=0.55, bus="music"),
    # 20-21: kutular
    cue(B(20), "chapter", sound=None, number=2, text="KUTULAR"),
    T(B(20), "Mario Kart'ta kutular da sırana bakıyor."),
    T(B(21), "Öndeysen çerçöp, gerideysen roket."),
    cue(B(20, 2), "chest_open", gain=0.7, which=0),
    cue(B(20, 3), "pebble", sound=lambda: sfx.blip(330), gain=0.6),
    cue(B(21, 2), "chest_open", gain=0.7, which=1),
    cue(B(21, 3), "rocket", sound=rocket_chord, gain=0.9),
    # 22-23: neden
    cue(B(22), "chapter", sound=None, number=3, text="NEDEN"),
    T(B(22), "Peki neden böyle yapıyorlar?"),
    T(B(23), "Yarış son tura kadar çekişmeli kalsın diye."),
    # 24-25: tartışma
    cue(B(24), "chapter", sound=None, number=4, text="TARTIŞMA"),
    cue(B(24), "focus", sound=None),
    T(B(24), "Ama oyuncular buna hile diyor."),
    T(B(24, 3), "Need for Speed'e o kadar şikâyet geldi ki"),
    T(B(25, 2), "stüdyo çıkıp açıklama yaptı."),
    cue(B(24), "tension", sound=lambda: tension_note(3.9, 58), gain=0.5, bus="music"),
    # 26: yeni isim
    cue(B(26), "title", sound=None, lines=("RUBBER", "BAND")),
    T(B(26), "Hatta bir stüdyo, kötü ünü yüzünden"),
    T(B(26, 3), "ona başka bir isim taktı."),
    cue(B(26, 2), "erase", sound="eraser", gain=0.7, then=("???",)),
    cue(B(26, 2), "erase_twang", sound="rubber_twang_reverse", gain=0.6),
    # 27-28: soru
    cue(B(27), "choice", sound=question_blip, gain=0.6),
    T(B(27), "Sence bu adil mi, hile mi?"),
    T(B(28), "Yorumlarda tartışalım."),
    cue(B(27), "pad", sound=lambda: pad(4.0), gain=0.45, bus="music"),
    # 29: son saniye tekrar
    cue(B(29), "replay", sound=None),
    *intro_sfx(B(29) - 30, skip=30, end=90),
    T(B(29), "Şimdi o son saniyeye bir daha bak."),
    # 30-31: kapanış
    cue(B(30), "outro", sound="chime", gain=0.8),
    T(B(30), "Oyunların perde arkası için takip et."),
])


def _tag():
    """--tag NAME: çıktılar eski dosyaların üstüne yazılmaz; stem'ler ve sessiz video
    output/003_rubber_band/NAME/ altına, son video 003_rubber_band_NAME.mp4 olarak yazılır."""
    return sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else None


def _out(name):
    t = _tag()
    return output_path(f"{VIDEO_ID}/{t}/{name}" if t else f"{VIDEO_ID}/{name}")


def render_audio(out_dir=None):
    out_dir = out_dir or str(Path(_out("mix.wav")).parent)
    tl = CUES.to_timeline(AudioTimeline(bus_gain={"music": 0.7, "sfx": 1.0, "ticks": 0.6}, fps=FPS))
    return tl.render_stems(out_dir, TOTAL, loop=True)


# ================================================================ GÖRÜNTÜ
import subprocess
from engine.props import *               # pixelkit + objeler + HUD
from engine import ui_v2, easing, safe_zone, style, race
from engine.easing import tween, clamp01
from engine.style import STYLE_V2 as S
from engine.safe_zone import SAFE
from engine.tiles.rampart import draw_rampart
from engine.sprites.karts import draw_kart
from engine.sprites.chest import chest_frames
from engine.sprites.item_icons import item_frames
from engine.sprites.chibi_mascot import chibi_frames
from engine.sprites.patent_doc import draw_patent_doc, draw_stamp, stamp_shake, LAND, DOC_W, DOC_H
from engine.sprites.finish_line import draw_finish_line
from engine.end_card import outro_window

style.use("v2")
safe_zone.use_layout("v2")
p = pal("blood_coal")
safe_zone.set_accent(p["accent"])
W, H, K = 270, 480, 4

# ---- yerleşim (270x480 tuval)
TEXTBOX = (17, 68, 239, 126)             # TOP_BAND: 2 satırlık yazı kutusu (gölgesiyle 240, 128)
SCENE_H = 223                            # yarış sahnesi y 0..222 (yol 187-222), altı sur duvarı
MINIMAP = (17, 230, 239, 274)            # MID_BAND'in altı
PX = 112                                 # oyuncunun (tabut kart) ekrandaki x'i
MOON = (206, 160)
WATERMARK_Y = 452
CHOICE = (17, 150, 239, 222)            # seçim panelleri (ortada 34 px maskot boşluğu)
EXIT = S["exit_frames"]
CH_SHOW = 45                             # bölüm etiketi kaç kare görünür (3 öğe kuralı: kısa)
FREEZE = B(2, 3)                         # 90: "Tesadüf değil." ve gizli lastiğin parladığı an (donma yok)
OUTRO = B(30)
TEXT_CUES = [c for c in CUES if c.kind == "text"]


def g_time(f):
    """Sahne zamanı: video hiç durmaz, kare ile aynı."""
    return f


def visible(f, spans):
    """spans içindeki aralığa göre appear argümanları (age, exit_age) ya da None.
    0'da başlayan aralık giriş animasyonu yapmaz (ilk kare dolu)."""
    for a, b in spans:
        if a <= f < b:
            age = f - a + (100 if a == 0 else 0)
            return age, (f - (b - EXIT) if f >= b - EXIT else None)
    return None


def chapter_spans():
    return [(c.frame, c.frame + CH_SHOW) for c in CUES if c.kind == "chapter"]


TEXTBOX_SPANS = [(0, B(11) ), (B(12), OUTRO)]
MINIMAP_SPANS = [(B(3) + 6, B(11)), (B(14), B(20)), (B(22) + CH_SHOW, B(24)), (B(24) + CH_SHOW, B(26))]
RANK_SPANS = [(0, B(12)), (B(12) + CH_SHOW, B(20)), (B(20) + CH_SHOW, B(22)), (B(22) + CH_SHOW, B(24)),
              (B(24) + CH_SHOW, B(27)), (B(29), OUTRO)]


# ---- yarışçılar: tur içindeki konum (0-1), anahtar karelerden ease_in_out ile
def keyed(f, keys):
    """keys: [(kare, değer), ...] sıralı. Aradaki kareler ease_in_out ile."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if f <= b:
            return tween(f, a, b, va, vb, "ease_in_out", ipx=False)
    return keys[-1][1]


POS = {   # bar 3'ten sonra (minimap dönemi)
    "player": [(B(3), 0.30), (B(4), 0.30), (B(5), 0.44), (B(6), 0.46), (B(7, 3), 0.82), (B(8), 0.84),
               (B(9), 0.58), (B(10), 0.55), (B(11), 0.56), (B(14), 0.45), (B(20), 0.45), (B(22), 0.40),
               (B(22, 3), 0.62), (B(24), 0.62), (B(24) + CH_SHOW, 0.80), (B(26), 0.82)],
    "bat":    [(B(3), 0.33), (B(4), 0.33), (B(5), 0.36), (B(6), 0.40), (B(7), 0.46), (B(7, 3), 0.50),
               (B(8), 0.66), (B(9), 0.70), (B(10), 0.68), (B(11), 0.70), (B(14), 0.88), (B(20), 0.88),
               (B(22), 0.80), (B(22, 3), 0.68), (B(24), 0.66), (B(24) + CH_SHOW, 0.48), (B(26), 0.50)],
    "ghost":  [(B(3), 0.10), (B(14), 0.50), (B(16), 0.50), (B(17), 0.50), (B(18), 0.80), (B(20), 0.80),
               (B(22), 0.70), (B(22, 3), 0.66), (B(26), 0.67)],
    "r1":     [(B(3), 0.05), (B(14), 0.30), (B(16), 0.52), (B(17), 0.36), (B(20), 0.36), (B(22), 0.40),
               (B(22, 3), 0.60), (B(26), 0.61)],
    "r2":     [(B(3), 0.02), (B(14), 0.10), (B(20), 0.10), (B(22), 0.30), (B(22, 3), 0.58), (B(26), 0.59)],
}


def pos(name, f):
    return keyed(f, POS[name])


def tension(f):
    if B(10) <= f < B(11) or B(24) <= f < B(26):
        return 0.95                                    # titrer
    d = pos("player", f) - pos("bat", f)
    return min(1.0, max(0.08, d / 0.34))


def rank(f):
    for a, n in ((B(29) + 28, 2), (B(29), 1), (B(22), 3), (B(20), 5), (B(14), 3), (B(8, 3), 2),
                 (B(4, 3), 1), (88, 2), (0, 1)):
        if f >= a:
            return n


# ---- yandan görünüm
def intro_rel(g):
    """İntroda yarasanın oyuncuya göre x farkı (px): uzaktan uçarak gelir, son saniyede geçer."""
    if g < 30:
        return -175
    if g < 75:
        return tween(g, 30, 75, -175, -12, "ease_in")
    if g < 90:
        return tween(g, 75, 90, -12, 44, "ease_out")
    return tween(g, 90, 120, 44, 96, "linear")          # geçtikten sonra uzaklaşmaya devam eder


def side_layout(f):
    """(sahne zamanı g, [(tür, x, şerit), ...], hız çizgisi 0-1, bitiş çizgisi x ya da None, intro mu)"""
    replay = B(29) <= f < OUTRO
    if f < B(3) or replay:
        g = 30 + (f - B(29)) if replay else g_time(f)
        rel = intro_rel(g)
        speed = 1.0 if 32 <= g < 90 else (0.6 if g < 120 else 0.35)
        fin = 340 - g * 172 // 90                       # yol hızıyla kayar
        return g, [("bat", PX + rel, 0), ("coffin", PX, 1)], speed, fin, True
    g = g_time(f)
    K_ = 420
    if B(20) <= f < B(22):                             # kutular: lider yarasa önde, oyuncu en sonda
        return g, [("bat", PX + 92, 0), ("coffin", PX - 30, 1)], 0.3, None, False
    if B(22) <= f < B(26):                             # burun buruna / tartışma: üç kart yan yana
        return g, [("bat", PX + 58, 0), ("ghost", PX - 60, 0), ("coffin", PX, 1)], 0.6, None, False
    pp = pos("player", f)
    karts = [("bat", PX + int((pos("bat", f) - pp) * K_), 0)]
    if f >= B(14):
        karts.append(("ghost", PX + int((pos("ghost", f) - pp) * K_), 1 if f >= B(22) else 0))
    karts.append(("coffin", PX, 1))
    vb = pos("bat", f + 2) - pos("bat", f - 2)
    speed = 0.9 if vb > 0.004 else 0.3
    if B(16) <= f < B(18):
        speed = 0.3 if f < B(17) else 0.9
    return g, karts, speed, None, False


def scene(f):
    """Arka plan: yarış sahnesi (üst), sur duvarı (alt). Döndürür (img, karts listesi, şerit bilgisi)."""
    img = Image.new("RGB", (W, H), p["bg0"])
    cam = tween(f, B(3), B(3) + 16, 0, 8, "ease_in_out") if B(3) <= f < B(29) else 0
    g, karts, speed, fin, intro = side_layout(f)
    scroll = g * 6
    info = race.race_scene(img, p, (0, cam, W - 1, SCENE_H - 1 + cam), scroll=scroll, f=g, speed=speed,
                           moon_xy=(MOON[0], MOON[1] - cam), moon_r=24)
    draw_rampart(img, p, SCENE_H + cam, parapet=False, scroll=scroll)
    if fin is not None:
        draw_finish_line(img, p, fin, info["road_top"] + 2, info["road_bottom"] - 1, g)
    placed = []
    for kind, x, lane in sorted(karts, key=lambda k: k[2]):          # arka şerit önce
        y = info["lanes"][lane] - 31 + (1 if (g // 3 + lane) % 4 == 0 else 0)
        if -60 < x < W + 10:
            draw_kart(img, p, kind, x, y, g // 2)
        placed.append((kind, x, y))
    return img, placed, info, intro, g


def rubber_side(img, placed, g, strong):
    """Yandan görünümde yarasa ile oyuncu arasındaki gizli lastik (intro: "Tesadüf değil." anı, tekrar)."""
    k = {kind: (x, y) for kind, x, y in placed}
    if "bat" not in k or "coffin" not in k:
        return
    (bx, by), (cx, cy) = k["bat"], k["coffin"]
    a, b = (bx + 6, by + 18), (cx + 46, cy + 16)
    d = ImageDraw.Draw(img)
    col = p["glow"] if strong else p["accent"]
    n = 12
    pts = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n + 2 * math.sin(i * 1.3 + g)) for i in range(n + 1)]
    d.line(pts, fill=p["bg0"], width=4)
    d.line(pts, fill=col, width=2)


# ---- UI parçaları
def textbox_draw(f):
    c = None
    for t in TEXT_CUES:
        if t.frame <= f:
            c = t
    def draw(layer):
        inner = ui_v2.textbox_v2(layer, p, TEXTBOX)
        if c is None:
            return
        age = f - c.frame + (6 if c.frame == 0 else 0)
        lines = wrap(c["text"], inner[2] - inner[0] - 14, "title", 16)
        n = 0
        for i, line in enumerate(lines[:2]):
            words = line.split()
            ui_v2.draw_words(layer, p, (inner[0] + 7, inner[1] + 3 + i * 18), words, age - n * 4, step=4)
            n += len(words)
    return draw


def minimap_draw(f):
    racers = [{"pos": pos("player", f), "kind": "player"}, {"pos": pos("bat", f), "kind": "bat"}]
    rub = None
    if f < B(11) or B(24) <= f < B(26):
        rub = {"a": 0, "b": 1, "tension": tension(f)}
    if f >= B(14):
        racers += [{"pos": pos("ghost", f), "kind": "ghost"}, {"pos": pos("r1", f), "kind": "rival"},
                   {"pos": pos("r2", f), "kind": "rival"}]
    if B(14) <= f < B(16):
        for c in CUES.between("target", B(14), B(16)):
            if f >= c.frame:
                who = {"HEDEF: 1": 1, "HEDEF: 2": 2, "HEDEF: 5": 4}[c["label"]]
                racers[who]["label"] = c["label"]
                if who == 2:                           # üç etiket yan yana sığmaz (3 x 80 px): ortadaki bir sıra yukarıda
                    racers[who]["label_dy"] = -24
    if B(16) <= f < B(18):
        if f >= B(16) + 6:
            racers[3]["arrow"] = -1                    # hedefinin önünde: yavaşlar
        if f >= B(17) + 6:
            racers[2]["arrow"] = 1                     # hedefinin gerisinde: gaza basar
    if B(18) <= f < B(20):
        racers[1]["frame"] = racers[2]["frame"] = f >= B(18) + 8
        if f >= B(18) + 8:
            racers[1]["label"] = "BAŞ RAKİP"

    def draw(layer):
        ui_v2.rounded_panel(layer, p, MINIMAP, 3, "night", "mid")
        race.minimap(layer, p, (MINIMAP[0] + 2, MINIMAP[1] + 2, MINIMAP[2] - 2, MINIMAP[3] - 2), racers, rub, f)
        _arrows(layer, racers)
    return draw


def _arrows(img, racers):
    """Minimapte hız okları (minimap grubunun parçası): yavaşlayana sola bakan bordo,
    hızlanana sağa bakan çift amber ok."""
    d = ImageDraw.Draw(img)
    x0, x1 = MINIMAP[0] + 2, MINIMAP[2] - 2
    ty = MINIMAP[3] - 2 - 7
    for r in racers:
        a = r.get("arrow")
        if not a:
            continue
        x = int(round(x0 + 6 + r["pos"] * (x1 - x0 - 14)))
        y = ty - 14
        col = p["main2"] if a < 0 else p["accent"]
        for k in ((0,) if a < 0 else (0, 6)):
            tip = x + a * (5 + k)
            d.polygon([(tip, y), (tip - a * 5, y - 4), (tip - a * 5, y + 4)], fill=p["bg0"])
            d.polygon([(tip - a, y), (tip - a * 5, y - 3), (tip - a * 5, y + 3)], fill=col)


def rank_draw(f):
    text = f"SIRA: {rank(f)}"
    w = text_width(text, "title", 16) + 14
    return lambda layer: ui_v2.pill_chip(layer, p, SAFE[2] - w, SAFE[3] - HUD_H, text, "light", "bg0", "moon")


@safe_zone.tracked("filigran")
def draw_watermark(img):
    t = "@Gwynbleiddev"
    draw_text(img, (W - 8 - text_width(t, "body", 16), WATERMARK_Y), t, p["light"], "body", 16, outline=p["bg0"])


def chest_scene(img, f, placed):
    """20-21: liderin ve sonuncunun üstünde sandık; açılınca çakıl / roket çıkar."""
    k = {kind: x for kind, x, y in placed}
    for which, kind, item, item_cue in ((0, "bat", "pebble", "pebble"), (1, "coffin", "rocket", "rocket")):
        cx = k[kind] + 18
        c = [c for c in CUES.between("chest_open", B(20), B(22)) if c["which"] == which][0]
        a = f - c.frame
        ch = chest_frames(p)[0 if a < 0 else min(3, a // 3 + 1)]
        ch = ch.resize((ch.width * 2, ch.height * 2), Image.NEAREST)      # 2x: telefonda seçilsin
        img.paste(ch, (cx - 6, 144), ch)
        ia = CUES.age(item_cue, f)
        if ia < 10 ** 6:
            y = tween(ia, 0, 6, 150, 132, easing.ease_out_back)
            it = item_frames(p)[item][(f // 3) % len(item_frames(p)[item])]
            it = it.resize((it.width * 2, it.height * 2), Image.NEAREST)
            img.paste(it, (cx - 2, y), it)


def patent_scene(img, f):
    """12-13: belge sağdan kayarak gelir, mühür vurur; tek öğe olarak ölçülür."""
    x = tween(f, B(12) + 10, B(12) + 26, SAFE[2] - DOC_W - 1, 73, "ease_out")   # güvenli alan içinden kayar
    st = CUES.last("stamp", f)
    sa = f - (st.frame - LAND) if st else -1
    y = 144 + stamp_shake(sa)
    before = np.array(img)
    with safe_zone.quiet():
        draw_patent_doc(img, p, x, y)
        if sa >= 0:
            draw_stamp(img, p, x + DOC_W // 2, y + DOC_H // 2 + 4, sa)
    safe_zone.report_diff("patent_doc", before, np.array(img))


def outro_expression(o):
    if 26 <= o < 30 or 64 <= o < 68:
        return "blink"
    return "smirk" if o >= 70 else "idle"


def cover_background():
    """tools/cover.py: kapağın arka planı, outro'nun altındaki sahneyle aynı kare."""
    return scene(B(29) - 1)[0]


def outro_frame(f):
    o = f - OUTRO
    base_img, placed, info, intro, g = scene(B(29) - 1)
    ui_v2.focus_dim(base_img, p, (0, 0, 0, 0), clamp01(o / 8), amount=0.6)
    win = outro_window("Gwynbleiddev", "Oyunların perde arkası için takip et.", outro_expression(o), p=p,
                       size=(W, H), hi=("takip et.",), base=base_img,
                       area=(SAFE[0] + 1, SAFE[1], SAFE[2] - 1, SAFE[3]))   # pencere kenarı 1 px dışarı taşar
    n = S["crossfade_frames"]
    img = ui_v2.dither_crossfade(base_img, win, (o + 1) / n) if o < n else win
    tail = TOTAL - f
    if tail <= n:                                       # döngü: son kareler ilk kareye erir
        with safe_zone.quiet():                         # ilk kare yalnız geçiş için: ölçülmez
            first = main_frame(0)
        img = ui_v2.dither_crossfade(img, first, 1 - (tail - 1) / n)
    draw_watermark(img)
    return img


def main_frame(f):
    img, placed, info, intro, g = scene(f)
    # gizli lastik: "Tesadüf değil." anında bir an parlar (video akar); tekrarda baştan sona görünür
    if FREEZE <= f < FREEZE + 15:
        rubber_side(img, placed, g, strong=(f - FREEZE) % 6 < 3)
    if B(29) <= f < OUTRO:
        rubber_side(img, placed, g, strong=f >= B(29) + 54)
    # odak karartma: minimap dışı bir ton koyu
    for c in CUES:
        if c.kind == "focus":
            start = c.frame if c.frame < B(20) else c.frame + CH_SHOW + 6
            end = B(11) if c.frame < B(20) else B(26)
            k = ui_v2.focus_k(f, start, end)
            if k:
                ui_v2.focus_dim(img, p, MINIMAP, k)
    if B(11) <= f < B(12) or B(26) <= f < B(29):                    # büyük başlık / seçim: sahne geri çekilir
        a = f - (B(11) if f < B(12) else B(26))
        ui_v2.focus_dim(img, p, (0, 0, 0, 0), clamp01((a + 1) / 6), amount=0.5)
    if B(20) <= f < B(22):
        chest_scene(img, f, placed)
    if B(12) <= f < B(14) and f >= B(12) + 10:
        if f < B(14) - EXIT:
            patent_scene(img, f)
    shake_ = (0, 0)
    # --- yazı/HUD öğeleri (en fazla 3)
    v = visible(f, TEXTBOX_SPANS)
    if v:
        ui_v2.appear(img, textbox_draw(f), *v, name="yazı kutusu")
    v = visible(f, MINIMAP_SPANS)
    if v:
        ui_v2.appear(img, minimap_draw(f), *v, name="minimap")
    v = visible(f, RANK_SPANS)
    if v:
        ui_v2.appear(img, rank_draw(f), *v, name="sıra")
    v = visible(f, chapter_spans())
    if v:
        c = CUES.last("chapter", f)
        ui_v2.appear(img, lambda l: ui_v2.chapter_tag_v2(l, p, c["number"], c["text"]), *v, name="chapter_tag")
    if B(11) <= f < B(12):
        a = f - B(11)
        out = ui_v2.appear(img, lambda l: race.big_title(l, p, ["RUBBER", "BAND"], a), a + 100,
                           f - (B(12) - EXIT) if f >= B(12) - EXIT else None, name="big_title")
        shake_ = (out or {}).get("shake", (0, 0))
        t = CUES.last("text", f)
        tw = text_width(t["text"], "title", 16)
        ui_v2.draw_words(img, p, ((W - tw) // 2, 254), t["text"].split(), a - 10, step=4)
    if B(26) <= f < B(27):
        a = f - B(26)
        ea = CUES.age("erase", f)
        out = ui_v2.appear(img, lambda l: race.big_title(l, p, ["RUBBER", "BAND"], a, erase_age=ea if ea < 10 ** 6 else None,
                                                         then=["???"]), a, f - (B(27) - EXIT) if f >= B(27) - EXIT else None,
                           name="big_title")
        shake_ = (out or {}).get("shake", (0, 0))
    if B(27) <= f < B(29):
        a = f - B(27)
        ui_v2.appear(img, lambda l: race.choice_panels(l, p, "ADİL", "HİLE", rect=CHOICE), a,
                     f - (B(29) - EXIT) if f >= B(29) - EXIT else None, name="choice_panels")
        if a >= 6 and f < B(29) - EXIT:
            spr = chibi_frames(p)["shrug"][(a // 15) % 2]
            big = spr.resize((32, 48), Image.NEAREST)
            pw = (CHOICE[2] - CHOICE[0] + 1 - 34) // 2
            img.paste(big, (CHOICE[0] + pw + 1, 166), big)
    race.shake(img, *shake_)
    draw_watermark(img)
    return img


def frame(f):
    return outro_frame(f) if f >= OUTRO else main_frame(f)


# ---- çıktı
PREVIEW = [("1 ilk kare", 0), ("1 uçuş", 60), ("2 tesadüf değil", FREEZE + 2), ("3 yukarı", B(3) + 20),
           ("4 öne geçtin", B(4) + 40), ("6 gerilir", B(7) + 10), ("8 geride", B(9) + 20), ("10 odak", B(10) + 30),
           ("11 başlık", B(11) + 8), ("11 başlık tam", B(11) + 45), ("12 patent", B(12) + 20), ("13 mühür", B(13) + 25),
           ("14 hedefler", B(15) + 10), ("16 oklar", B(17) + 30), ("18 baş rakip", B(19)), ("20 kutular", B(20) + 25),
           ("21 roket", B(21) + 40), ("22 burun buruna", B(23) + 20), ("24 tartışma", B(25) + 10),
           ("26 silinme", B(26) + 22), ("26 ???", B(26) + 50), ("27 seçim", B(27) + 30), ("29 tekrar", B(29) + 50),
           ("30 outro", B(30) + 40), ("31 son kare", TOTAL - 1)]


def tracked_frame(f):
    safe_zone.begin_frame(f)
    try:
        return frame(f)
    finally:
        safe_zone.end_frame()


def preview(items=None):
    items = items or PREVIEW
    safe_zone.reset()
    frames = [(n, f, tracked_frame(f)) for n, f in items]
    outs = []
    for suffix, fx_ in (("", lambda im: im), ("_safe", safe_zone.overlay)):
        tiles = []
        for name_, f, im in frames:
            im = fx_(im)
            card = Image.new("RGB", (im.width, im.height + 22), (14, 14, 16))
            card.paste(im, (0, 0))
            draw_text(card, (2, im.height + 2), f"{name_}  f{f} {f / FPS:.1f}s", (230, 225, 215), "body", 16)
            tiles.append(card)
        cols = 7
        rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
        cw, ch = tiles[0].width + 8, tiles[0].height + 8
        sheet = Image.new("RGB", (cols * cw + 8, len(rows) * ch + 8), (14, 14, 16))
        for r_, row in enumerate(rows):
            for c_, t in enumerate(row):
                sheet.paste(t, (8 + c_ * cw, 8 + r_ * ch))
        out = _out(f"preview{suffix}_sheet.png")
        sheet.save(out)
        outs.append(out)
        for _, f, im in frames:
            upscale(fx_(im), 2).save(_out(f"preview/f{f:04d}{suffix}.png"))
    safe_zone.check(strict="--strict-safe" in sys.argv)
    return outs


def render_video():
    silent = _out("video_silent.mp4")
    final = output_path(f"{VIDEO_ID}/{VIDEO_ID}_{_tag()}.mp4" if _tag() else f"{VIDEO_ID}/{VIDEO_ID}.mp4")
    if _tag() and Path(final).exists():
        raise SystemExit(f"{final} zaten var; üstüne yazılmaz (başka bir --tag ver)")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W * K}x{H * K}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-level", "4.1", "-movflags", "+faststart", silent]
    safe_zone.reset()
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(TOTAL):
        pr.stdin.write(crt_finish(upscale(tracked_frame(f), K), K).tobytes())
    pr.stdin.close(); pr.wait()
    safe_zone.check(strict="--strict-safe" in sys.argv)   # hata varsa son MP4 üretilmez
    stems = render_audio()
    mux(silent, stems["mix"], final)
    return final


if __name__ == "__main__":
    if "--none" in sys.argv:
        pass
    elif "--audio" in sys.argv:
        for k, v in render_audio().items():
            print(k, v)
    elif "--preview" in sys.argv:
        print(preview())
    else:
        print(render_video())
