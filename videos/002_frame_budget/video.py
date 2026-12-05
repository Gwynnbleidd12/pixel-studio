"""002: Bir karenin ömrü (frame budget). 120 BPM, 60 fps, sesli anlatım yok.

v2 yapısı: INTRO (2 ölçü, 4 sn) + ANA VİDEO (18 ölçü, 36 sn, v1 ile kare kare aynı)
+ OUTRO (1 ölçü, 2 sn) = 42 sn = 2520 kare. Ana bölümün cue'ları INTRO kadar kaydırılır;
ana bölümün görüntü kodu aynı listeyi CUES.shifted(-INTRO) ile kendi yerel karesinde okur,
böylece v1'in görüntü kodu satırı satırına aynı kalır.

Neden 60 fps? Video "bu sahne saniyede 60 kez çiziliyor" diyor; bunun ekrandaki sahne için
de doğru olması gerekiyor. 60 fps'de 1 vuruş = 30 kare, 1 ölçü = 120 kare, 36 sn = 2160 kare,
kare başına 800 ses örneği.

Bütün zamanlama tek bir CUES listesinde. Ses tarafı listeden timeline'ı kurar, görüntü
tarafı her karede aynı listeye "şu an ne oluyor?" diye sorar. Bir şeyin zamanını
değiştirmek için sadece build_cues() içindeki satırı değiştir; ses ve görüntü birlikte kayar.

Kullanım:
  python videos/002_frame_budget/video.py --audio     # sadece ses: output/002_frame_budget/*.wav
  python videos/002_frame_budget/video.py --preview   # her bölümden kareler (PNG)
  python videos/002_frame_budget/video.py             # tam render + mux -> 002_frame_budget_v3.mp4
  python videos/002_frame_budget/video.py --strict-safe   # güvenli alan taşması varsa hata ver
  python videos/002_frame_budget/video.py --layout v2     # v2 yerleşimi (regression bununla)

YERLEŞİM: v3 (varsayılan, "safe") her yazı ve HUD öğesini Reels/Shorts güvenli kutusuna
(engine/safe_zone.SAFE) koyar. v2 eski yerleşim; ses, yazı ve zamanlama ikisinde de aynı.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
from engine.audio import *
from engine.audio import fx
from engine.audio.synth import samples, fade
from engine.pixelkit import output_path

VIDEO_ID = Path(__file__).resolve().parent.name
LAYOUT = sys.argv[sys.argv.index("--layout") + 1] if "--layout" in sys.argv else "safe"
assert LAYOUT in ("safe", "v2"), LAYOUT
SAFE_L = LAYOUT == "safe"
VERSION = "v3" if SAFE_L else "v2"
FPS = 60
BPM = 120
BARS = 18
TOTAL = bar(BARS, fps=FPS)   # 2160 kare: ANA bölüm (v1'in tamamı)
INTRO = bar(2, fps=FPS)      # 240 kare = 4 sn
OUTRO = bar(1, fps=FPS)      # 120 kare = 2 sn
FULL = INTRO + TOTAL + OUTRO  # 2520 kare = 42 sn


def at(n, b=0.0):
    """n. ölçünün (1'den sayılır) b. vuruşu -> kare. at(3) = 240, at(5, 2) = 540."""
    return bar(n - 1, fps=FPS) + int(round(b * FPS * 60 / BPM))


# ---------------------------------------------------------------- MİNİ OYUN MODELİ
# Oyun 240 karelik (4 sn) bir döngü. g = döngü içindeki kare. Gerçek hız bölümlerinde
# g = (f + PHASE) % CYCLE; f=2160'ta g, f=0'daki değerine döner -> video dikişsiz döngü.
CYCLE = 240
PHASE = 116         # f=240'ta (donma anı) oyun g=116'da: zıplama tuşunun basıldığı kare.
                    # Böylece video da (f=0) ve son bölüm de (f=1920) zıplamayla başlar.
JUMP_G, JUMP_LEN = 116, 60
JUMP_H = 24 if SAFE_L else 30        # v3: zıplamanın tepesi süre çubuğunun altında kalsın
DIVE = (80, 144)    # yarasanın kanatlarını kapatıp daldığı aralık
EXIT_G = 220        # yarasa ekrandan çıkar
FLAPS = [0, 24, 48, 72, 152, 176, 200]  # kanat inişleri (ses buralarda)
REALTIME = [(0, at(3)), (at(16), TOTAL)]
# Oyun kendi küçük dünyasında (135x140) çizilir ve ekrana 2x büyütülüp alt bölgeye konur:
# 16x24'lük chibi 270 px genişlikte çok küçük kalıyordu. HUD ve yazılar 1x, keskin.
# v3: zemin yukarı alındı (ekranda y=308): maskot güvenli kutunun içinde durur; oyun dünyası
# aşağı doğru uzar (surun altı ekranın dibine kadar duvar) ama orada hiçbir yazı yok.
GW, GZ = 135, 2
GH = 198 if SAFE_L else 140
GX0, GY0 = 0, (84 if SAFE_L else 200)   # oyun penceresinin ekrandaki sol üst köşesi
BAT_Y0, BAT_EXIT_Y = (72, 50) if SAFE_L else (40, 20)   # yarasanın süzülme ve kaçış yüksekliği
MASCOT_X, GROUND_Y = 28, 112        # oyun koordinatı


def to_screen(x, y):
    return int(round(GX0 + x * GZ)), int(round(GY0 + y * GZ))


def pan_of(game_x):
    return float(np.clip((GX0 + game_x * GZ - 135) / 135, -1, 1))


def game_g(f):
    return (f + PHASE) % CYCLE


def jump_height(g):
    if JUMP_G <= g < JUMP_G + JUMP_LEN:
        t = (g - JUMP_G) / JUMP_LEN
        return 4 * JUMP_H * t * (1 - t)
    return 0.0


def bat_pos(g):
    """Yarasanın (x, y) konumu döngü içinde. 0-80: sağdan süzülür, 80-144: maskota dalar,
    144-220: yukarı-sola kaçar, sonrası ekran dışı (döngü başında yine sağdan girer)."""
    def lerp(a, b, k):
        return a + (b - a) * k
    if g < DIVE[0]:
        k = g / DIVE[0]
        return lerp(150, 78, k), BAT_Y0 + 3 * np.sin(g / 10)
    if g < DIVE[1]:
        k = (g - DIVE[0]) / (DIVE[1] - DIVE[0])
        k2 = k * k  # hızlanarak dalış
        return lerp(78, MASCOT_X + 8, k), lerp(BAT_Y0, GROUND_Y - 14, k2)
    if g < EXIT_G:
        k = (g - DIVE[1]) / (EXIT_G - DIVE[1])
        return lerp(MASCOT_X + 8, -20, k), lerp(GROUND_Y - 14, BAT_EXIT_Y, np.sqrt(k))
    return 170, BAT_Y0


def realtime_frames():
    for f0, f1 in REALTIME:
        yield from range(f0, f1)


# ---------------------------------------------------------------- MÜZİK
TICK_EVERY_BEAT = "x...x...x...x..."
SONG_BARS = [
    Bar("full", "Dm"), Bar("full", "Bb"),                                          # 1-2  HOOK
    Bar("thin", "Gm", patterns={"kick": "....x...x...x...", "tick": "....x...x...x..."}),  # 3 DONDUR (1. vuruş tape_stop'a kalır)
    Bar("thin", "A", patterns={"tick": TICK_EVERY_BEAT}),                          # 4    GİRDİ
    Bar("thin", "Dm", patterns={"tick": TICK_EVERY_BEAT}),                         # 5-6  GÜNCELLE
    Bar("thin", "Bb", patterns={"tick": TICK_EVERY_BEAT}),
    Bar("thin", "Dm", patterns={"tick": TICK_EVERY_BEAT}),                         # 7-8  ÇİZ (katman notaları Dm arpeji)
    Bar("thin", "Dm", patterns={"tick": TICK_EVERY_BEAT}),
    Bar("thin", "A", patterns={"tick": TICK_EVERY_BEAT}),                          # 9    GÖSTER
    Bar("break", "Bb"), Bar("break", "Gm"),                                        # 10-11 TWIST
    Bar("build", "A"), Bar("build", "A"), Bar("build", "A"), Bar("build", "A"),    # 12-15 HIZLAN
    Bar("full", "Dm"), Bar("full", "Bb"),                                          # 16-17 GERÇEK HIZ
    Bar("full", "A"),                                                              # 18   LOOP (A -> başa Dm)
]
song = Song(SONG_BARS, bpm=BPM, fps=FPS)
assert song.frames == TOTAL

# INTRO: thin, sadece kick + bas (dörtnala). Dm -> A; A ana videonun ilk Dm'sine çözülür.
GALLOP = "x..x..x.x..x..x."
INTRO_BARS = [Bar("thin", "Dm", play=("kick", "bass"), patterns={"bass": GALLOP}),
              Bar("thin", "A", play=("kick", "bass"), patterns={"bass": GALLOP})]
# OUTRO: ölçü 18'in A'sı Dm'ye çözülür; tek vuruş + yarım ölçü arpej, sonra nefes.
# Başa sarınca intro'nun Dm'si aynı akorda devam eder.
OUTRO_BARS = [Bar("full", "Dm", play=("kick", "bass", "arp"),
                  patterns={"kick": "x.......x.......", "bass": "x.......x.......",
                            "arp": "xxxxxxxx........"})]
full_song = Song(INTRO_BARS + SONG_BARS + OUTRO_BARS, bpm=BPM, fps=FPS)
assert full_song.frames == FULL

# Intro takılmaları: (başladığı kare, donma süresi). ~0,5 / 1,7 / 2,9 sn.
# 60 fps'de 12/16/20 kare = 30 fps'deki 6/8/10 kare ile aynı süre (0,20 / 0,27 / 0,33 sn).
HITCHES = [(30, 12), (102, 16), (174, 20)]


def full_music():
    """Tam şarkı; intro'daki her takılmada müzik de takılır: donmanın ilk yarısında
    ilk 1/8'lik parça 4 kez kekeler (stutter), ikinci yarısı susar (drop_beat).
    Donma bitince müzik gerçek zamandaki yerinden devam eder: oyun gibi 'atlar'."""
    x = full_song.render(loop=True)
    for f, n in HITCHES:
        a, L = frame_to_sample(f, FPS), n * SPF_60
        x = fx.stutter(x, a, L // 8, 4)
        x = fx.drop_beat(x, a + L // 2, L - L // 2)
    return x


def tape_stop_sound():
    """Hook müziği (full) 3. ölçüye devam etseydi nasıl çalacaksa o sesi alır ve yavaşlatarak
    durdurur. Böylece 'kare donar' anında müziğin kendisi bant gibi durur."""
    cont = Song(SONG_BARS[:2] + [Bar("full", "Gm")], bpm=BPM).render()
    a = frame_to_sample(at(3), FPS)
    return fx.tape_stop(cont[a:a + samples(0.7)], 0, dur=0.5)


def place_ticks(n, positions, tick=None):
    tick = sfx.tick() if tick is None else tick
    out = np.zeros(n + len(tick))
    for s in positions:
        out[s:s + len(tick)] += tick
    return out[:n]


SPF_60 = spf(FPS)        # 800
TICK_PERIOD = SR // 60   # 800 örnek = saniyede 60 tık = videonun her karesine tam bir tık


def hum(f0, f1):
    """Saniyede 60 tık: oyunun kare saati. Tıklar videonun 0. örneğinden itibaren 800'ün
    katlarına oturur; böylece sondaki uğultu baştakine faz kaymadan bağlanır."""
    a, b = frame_to_sample(f0, FPS), frame_to_sample(f1, FPS)
    first = -(-a // TICK_PERIOD) * TICK_PERIOD
    return place_ticks(b - a, np.arange(first, b, TICK_PERIOD) - a)


def tick_ramp(f0, f1, r0=2.0, r1=60.0):
    """f0'dan f1'e 2 -> 60 tık/sn hızlanma. Hız eğrisi, toplam tık sayısı tam sayı çıkacak
    kadar ölçeklenir (%1'den az): son tık tam f1'deki uğultu tıkına denk gelir, dikiş olmaz."""
    n = frame_to_sample(f1, FPS) - frame_to_sample(f0, FPS)
    k = np.linspace(0, 1, n)
    rate = r0 * (r1 / r0) ** k
    total = rate.sum() / SR
    rate *= round(total) / total
    audio, _ = click_train(rate=rate)
    return audio


# ---------------------------------------------------------------- CUES
LAYERS = ["gök", "ay", "şato", "zemin", "yarasa", "oyuncu", "arayüz"]
LAYER_NOTES = [62, 65, 69, 74, 77, 81, 86]   # D4 F4 A4 D5 F5 A5 D6: yukarı Dm arpeji


def build_main_cues():
    """Ana bölüm (v1), yerel karelerle: 0 = ana videonun ilk karesi. Müzik burada değil:
    tam şarkı (intro + ana + outro) tek parça olarak build_cues() içinde."""
    C = []
    add = C.append
    # --- kare saati (ticks bus)
    add(cue(0, "hum", sound=lambda: hum(0, at(3)), gain=0.25, bus="ticks"))
    add(cue(at(12), "click_train", sound=lambda: tick_ramp(at(12), at(16)), gain=0.6, bus="ticks"))
    add(cue(at(16), "hum", sound=lambda: hum(at(16), TOTAL), gain=0.25, bus="ticks"))

    # --- mini oyun efektleri (gerçek hız bölümlerinde, oyun döngüsüne göre)
    for f in realtime_frames():
        g = game_g(f)
        if g == JUMP_G:
            add(cue(f, "jump", gain=0.6, pan=pan_of(MASCOT_X + 8)))
        if g == JUMP_G + JUMP_LEN:
            add(cue(f, "land", gain=0.5, pan=pan_of(MASCOT_X + 8)))
        if g in FLAPS:
            bx, _ = bat_pos(g)
            add(cue(f, "wing_flap", gain=0.45, pan=pan_of(bx)))

    # --- 1-2 HOOK
    add(cue(0, "section", sound=None, name="hook"))
    add(cue(0, "badge", sound=None, text="GERÇEK HIZ", icon="play"))
    add(cue(0, "fps", sound=None, value=60))
    add(cue(0, "text", sound=None, lines=["Bu sahne saniyede 60 kez", "baştan çiziliyor."], hi=["60"]))

    # --- 3 DONDUR
    add(cue(at(3), "section", sound=None, name="freeze"))
    add(cue(at(3), "tape_stop", sound=tape_stop_sound, gain=0.9, bus="music"))
    add(cue(at(3), "badge", sound=None, text="720 KAT YAVAŞ", icon="pause"))
    add(cue(at(3), "fps", sound=None, value=None))
    add(cue(at(3, 1), "budget", sound=None, on=True))
    add(cue(at(3), "text", sound=None, lines=["Tek bir kareyi açalım."], hi=["kareyi"]))
    add(cue(at(3, 2), "text", sound=None, lines=["Tek bir kareyi açalım.", "Süre: 16,7 milisaniye."],
            hi=["16,7"], keep=1))

    # --- 4 GİRDİ
    add(cue(at(4), "chapter", sound=None, number=1, title="GİRDİ"))
    add(cue(at(4), "text", sound=None, lines=["Hangi tuşa basıldı?"], hi=["tuşa"]))
    add(cue(at(4, 1), "key", gain=0.9, sound="key_click", label="Z"))
    add(cue(at(4, 1), "callout", sound=None, text="TUŞ: ZIPLA"))
    # Dilimler: bir karenin 16,7 ms'si 6-18 sn arasına (12 sn) eşit hızla yayılır -> 720 kat yavaş.
    # Her dilimin ms payı süresiyle orantılı (2:4:4:2 sn); "temsili" etiketiyle gösterilir.
    add(cue(at(4), "slice", sound=None, index=0, end=at(5)))

    # --- 5-6 GÜNCELLE
    add(cue(at(5), "chapter", sound=None, number=2, title="GÜNCELLE"))
    add(cue(at(5), "text", sound=None, lines=["Fizik."], hi=["Fizik."]))
    add(cue(at(5), "arrow_v", sound=lambda: sfx.blip(880), gain=0.6))
    add(cue(at(5, 1), "arrow_g", sound=lambda: sfx.blip(660), gain=0.6))
    add(cue(at(5, 4), "text", sound=None, lines=["Fizik. Çarpışma."], hi=["Çarpışma."], keep=1))
    add(cue(at(5, 4), "hitbox", sound="hitbox_beep", gain=0.5))
    add(cue(at(5, 6), "text", sound=None, lines=["Fizik. Çarpışma.", "Düşman kararı."], hi=["kararı."], keep=2))
    add(cue(at(5, 6), "bubble", sound="wing_flap", gain=0.6, pan=0.2))
    add(cue(at(5), "slice", sound=None, index=1, end=at(7)))

    # --- 7-8 ÇİZ
    add(cue(at(7), "chapter", sound=None, number=3, title="ÇİZ"))
    add(cue(at(7), "buffer", sound=None, label="ARKA TAMPON"))
    add(cue(at(7), "text", sound=None, lines=["Arkadan öne,", "katman katman."], hi=["katman"]))
    add(cue(at(8), "text", sound=None, lines=["Ama ekranda değil,", "gizli bir tuvalde."], hi=["gizli"]))
    for i, (name, m) in enumerate(zip(LAYERS, LAYER_NOTES)):
        add(cue(at(7, i), "layer", sound=lambda m=m: sfx.layer_note(m), gain=0.7, index=i, name=name))
    add(cue(at(7), "slice", sound=None, index=2, end=at(9)))

    # --- 9 GÖSTER
    add(cue(at(9), "chapter", sound=None, number=4, title="GÖSTER"))
    add(cue(at(9), "swap", sound="buffer_swap", gain=0.9))
    add(cue(at(9), "text", sound=None, lines=["Bitince iki tuval", "yer değiştirir."], hi=["iki"]))
    add(cue(at(9), "slice", sound=None, index=3, end=at(10)))   # çubuk 9. ölçünün sonunda tam 16,7'de dolar

    # --- 10-11 TWIST
    add(cue(at(10), "section", sound=None, name="twist"))
    add(cue(at(10), "chapter", sound=None, number=None, title=None))
    add(cue(at(10), "text", sound=None, lines=["Süre biterse?"], hi=["biterse?"]))
    add(cue(at(10, 2), "text", sound=None, lines=["Ekran eski kareyi", "tekrar gösterir."], hi=["eski"]))
    add(cue(at(11), "text", sound=None, lines=["Buna takılma diyoruz."], hi=["takılma"]))
    add(cue(at(10, 3), "glitch", gain=0.7))
    add(cue(at(11, 3), "glitch", gain=0.7, sound=lambda: sfx.glitch(9)))
    add(cue(at(10), "heavy", sound=None, end=at(10, 2), ms=21.0))   # ağır kare: 16,7'yi geçer
    add(cue(at(10, 2), "strip", sound=None))                          # eski kare iki kez

    # --- 12-15 HIZLAN
    add(cue(at(12), "section", sound=None, name="speedup"))
    # Her ölçüde döngü 1, 2, 4, 8 kez döner. Ölçü 2 sn; bir tur = 1 oyun karesi = 1/60 sn.
    # 1 tur/2 sn -> 120 kat yavaş, 2 tur -> 60, 4 tur -> 30, 8 tur -> 15 kat yavaş.
    for i, n in enumerate(range(12, 16)):
        passes = 2 ** i
        add(cue(at(n), "badge", sound=None, text=f"{120 // passes} KAT YAVAŞ", icon="ff"))
        add(cue(at(n), "x2", sound=None, level=i))
        add(cue(at(n), "loops", sound=None, passes=passes, end=at(n + 1)))
        # riser flaşa doğru yükselir: 1 sn önce başlar, ölçü başında biter
        add(cue(at(n) - sec(1.0, FPS), "x2_riser", gain=0.45))
    for n, lines in zip(range(12, 16), [["Sonra döngü", "baştan başlar."], ["Ve yine."],
                                         ["Saniyede 60 kez."], ["Bu hızda tıklar", "sese dönüşür."]]):
        add(cue(at(n), "text", sound=None, lines=lines, hi=["baştan", "yine.", "60", "sese"]))

    # --- 16-17 GERÇEK HIZ (ikinci satır, ilkinden TAM 3 sn = 180 kare sonra)
    add(cue(at(16), "section", sound=None, name="realtime"))
    add(cue(at(16), "badge", sound=None, text="GERÇEK HIZ", icon="play"))
    add(cue(at(16), "fps", sound=None, value=60))
    add(cue(at(16), "budget", sound=None, on=False))
    add(cue(at(16), "text", sound=None, lines=["Bu yazı 3 saniyedir", "ekranda."], hi=["3"], instant=True))
    add(cue(at(16) + sec(3.0, FPS), "text", sound=None, lines=["Bu yazı 3 saniyedir", "ekranda.", "180 kare geçti."],
            hi=["180"], keep=2, instant=True))

    # --- 18 LOOP
    add(cue(at(18), "section", sound=None, name="loop"))
    add(cue(at(18), "text", sound=None, lines=[]))
    return Cues(C)


def intro_g(f):
    """Intro'daki oyun karesi. Normalde gerçek zaman: ana videoyla aynı formül, INTRO = 240
    = CYCLE olduğu için intro'nun son karesi ana videonun ilk karesine kesintisiz bağlanır.
    Takılmada g donar, bitince gerçek zamandaki yerine sıçrar (atlanan hareket)."""
    for h, n in HITCHES:
        if h <= f < h + n:
            return game_g(h)
    return game_g(f)


def build_intro_cues():
    C = []
    add = C.append
    add(cue(0, "music", sound=full_music, bus="music"))
    add(cue(0, "section", sound=None, name="intro"))
    add(cue(0, "intro_title", sound=None, lines=["Oyunlar neden", "takılır?"], hi=["takılır?"]))
    add(cue(at(1, 2), "intro_sub", sound=None, text="Hiç düşündün mü?"))
    # oyun efektleri: sadece görünen hareketle; donmada atlanan olaylar çalmaz
    prev = None
    for f in range(INTRO):
        g = intro_g(f)
        if g != prev:
            if g == JUMP_G:
                add(cue(f, "jump", gain=0.6, pan=pan_of(MASCOT_X + 8)))
            if g == JUMP_G + JUMP_LEN:
                add(cue(f, "land", gain=0.5, pan=pan_of(MASCOT_X + 8)))
            if g in FLAPS:
                add(cue(f, "wing_flap", gain=0.45, pan=pan_of(bat_pos(g)[0])))
        prev = g
    for i, (h, n) in enumerate(HITCHES):
        L = n * SPF_60
        add(cue(h, "hitch", gain=0.55, end=h + n,
                sound=lambda L=L, i=i: fade(sfx.glitch(20 + i)[:L], 0, 0.01)))
    return C


def build_outro_cues():
    o = INTRO + TOTAL
    return [cue(o, "section", sound=None, name="outro"),
            cue(o + OUTRO_OPEN[0], "outro_open", sound="chime", gain=0.7, end=o + OUTRO_OPEN[1])]


OUTRO_OPEN = (10, 34)      # pencere outro'nun 10-34. karelerinde pixel_wipe ile açılır
CUES = Cues(build_intro_cues() + build_main_cues().shifted(INTRO).items + build_outro_cues())
MAIN = CUES.shifted(-INTRO)    # ana bölümün görüntü kodu: aynı liste, yerel kare


# ---------------------------------------------------------------- GÖRÜNTÜ
import subprocess
from functools import lru_cache
from engine.props import *          # pixelkit + objeler + HUD
from engine.sprites.chibi_mascot import chibi_frames
from engine.sprites.bat import bat_frames, FLAP_CYCLE
from engine.tiles.rampart import draw_rampart
from engine.end_card import outro_window

from engine import safe_zone
from engine.safe_zone import SAFE
from engine import style
style.use("v1")   # eski video: görünüm v1'de kalır (kareler birebir aynı)

p = pal("blood_coal")
W, H, K = 270, 480, 4
MAX_MS, BUDGET = 22.0, 16.7
FPS_W = text_width("60 FPS", "title", 16) + 8          # fps_counter kutusunun genişliği
if SAFE_L:
    # Güvenli kutu (17, 68, 240, 312). Yukarıdan aşağı:
    #   68-89   rozet (sol) + fps (sağ)
    #   93-163  yazı kutusu
    #   165-188 bölüm etiketi (sol) + "temsili" notu (sağ)
    #   189-217 süre çubuğu, altında "0" ve "16,7 ms"
    #   219-240 tampon etiketi (sol) / DÖNGÜ (sağ)
    #   240-312 oyun: maskot 262-308, zemin 308; sağ altta imza
    BADGE_XY = (SAFE[0], SAFE[1])
    FPS_XY = (SAFE[2] - FPS_W, SAFE[1])
    BOX = (SAFE[0] + 1, 94, SAFE[2] - 1, 162)   # y2k_window kenarı kutunun 1 px dışına çizer
    BAR_XY, BAR_W = (SAFE[0] + 1, 190), SAFE[2] - SAFE[0] - 2
    BUF = (SAFE[0], 240, SAFE[2], SAFE[3])
    MOON_XY, HEART_XY = (100, 86), (12, 81)
    CASTLE = [(68, 67, 14, "wall"), (82, 11, 30, "spire"), (116, 9, 22, "spire"),
              (0, 28, 10, "wall"), (9, 8, 20, "spire")]
    TITLE_Y = 238
    STRIP_H = 30          # küçük resimler alçak: alt yazıları imzaya değmesin
    KEY_XY, CALLOUT_TARGET, CALLOUT_BOX = (196, 262), (205, 262), (112, 222)
    ARROW_V, ARROW_G = (14, -14), (0, 12)
    STRIP_Y, STRIP_XS, STRIP_TAG_Y, STRIP_CROP = 242, (34, 160), 220, (16, 252, 136, 312)
    X2_CENTER = (128, 254)
    WATERMARK_Y = 294
    INTRO_TITLE_Y, INTRO_MAX_W = 98, SAFE[2] - SAFE[0]
    INTRO_FPS_XY = FPS_XY
    OUTRO_AREA = SAFE
else:
    BADGE_XY = (6, 6)
    FPS_XY = (W - 6 - FPS_W, 6)
    BOX = (8, 34, 262, 104)
    BAR_XY, BAR_W = (16, 150), 238
    BUF = (2, 200, 267, 477)
    MOON_XY, HEART_XY = (106, 26), (7, 8)
    CASTLE = [(68, 67, 18, "wall"), (82, 11, 46, "spire"), (116, 9, 33, "spire"),
              (0, 28, 13, "wall"), (9, 8, 31, "spire")]
    TITLE_Y = 222
    KEY_XY, CALLOUT_TARGET, CALLOUT_BOX = (196, 440), (205, 440), (130, 396)
    ARROW_V, ARROW_G = (26, -36), (0, 24)
    STRIP_Y, STRIP_XS, STRIP_TAG_Y, STRIP_CROP = 226, (42, 168), 204, (16, 300, 136, 380)
    STRIP_H = 40
    X2_CENTER = (W // 2, 270)
    WATERMARK_Y = H - 24
    INTRO_TITLE_Y, INTRO_MAX_W = 92, None
    INTRO_FPS_XY = (W - 6 - FPS_W, H - 28 - HUD_H)
    OUTRO_AREA = None
SLICE_ROLES = ["moon", "accent", "brown", "light"]
SLICE_MS = [BUDGET * s / 12 for s in (2, 4, 4, 2)]   # süreyle orantılı: 720 kat her yerde aynı
HEAVY_MS = [SLICE_MS[0], 8.2, 8.0, 2.0]               # ağır kare: toplam 21 ms
CHAPTERS = {0: (1, "GİRDİ"), 1: (2, "GÜNCELLE"), 2: (3, "ÇİZ"), 3: (4, "GÖSTER")}
WORD_STEP = 8                                # yazıda kelimeler arası kare (16'lık notaya yakın)


# ---- sahne katmanları (ÇİZ bölümünde tek tek eklenir). Gök ekranın tamamında 1x;
# diğer katmanlar oyun yüzeyine (135x140, şeffaf) çizilir, 2x büyütülüp üstüne konur.
@lru_cache(maxsize=None)
def _sky():
    img = Image.new("RGB", (W, H), p["night"])
    dither_gradient(img, (0, 0, W, 330), p["bg0"], p["night"])
    stars(img, p, seed=12, n=80, area=(0, 0, W, 330), t=0.0)
    return img


def layer_moon(img, g):
    moon(img, p, MOON_XY[0], MOON_XY[1], 8, body="moon", crater="fang", halo="night")


def layer_castle(img, g):
    castle(img, p, GROUND_Y - 16, CASTLE)


def layer_ground(img, g):
    draw_rampart(img, p, GROUND_Y, scroll=int(g))   # 1 px/kare; 240 kare = 15 tile, dikişsiz


def layer_bat(img, g):
    if g >= EXIT_G:
        return
    bx, by = bat_pos(g)
    fr = bat_frames(p, "left")
    f = fr["dive"][0] if DIVE[0] <= g < DIVE[1] else fr["flap"][FLAP_CYCLE[((g + 12) // 6) % 4]]
    img.paste(f, (int(bx) - 8, int(by) - 5), f)


def mascot_sprite(g):
    fr = chibi_frames(p)
    if JUMP_G <= g < JUMP_G + JUMP_LEN:
        t = (g - JUMP_G) / JUMP_LEN
        return fr["jump_up" if t < 0.4 else ("jump_apex" if t < 0.6 else "fall")][0]
    if JUMP_G + JUMP_LEN <= g < JUMP_G + JUMP_LEN + 8:
        return fr["land"][0]
    return fr["run"][(g // 5) % 6]          # 30 karelik koşu; 240'a tam bölünür


def mascot_top(g):
    return GROUND_Y - 23 - int(round(jump_height(g)))


def layer_player(img, g):
    f = mascot_sprite(g)
    img.paste(f, (MASCOT_X, mascot_top(g)), f)


def layer_ui(img, g):
    for i in range(3):
        heart(img, p, HEART_XY[0] + i * 8, HEART_XY[1], 2)


LAYER_FUNCS = [None, layer_moon, layer_castle, layer_ground, layer_bat, layer_player, layer_ui]


@lru_cache(maxsize=512)
def scene(g, upto=7):
    """Oyunun g karesi, ekran boyutunda. upto: kaç katman çizilsin (ÇİZ bölümü için)."""
    img = _sky().copy() if upto >= 1 else Image.new("RGB", (W, H), p["bg0"])
    game = Image.new("RGBA", (GW, GH), (0, 0, 0, 0))
    for fn in LAYER_FUNCS[1:upto]:
        fn(game, g)
    big = game.resize((GW * GZ, GH * GZ), Image.NEAREST)
    img.paste(big, (GX0, GY0), big)
    return img


# ---- cue okuma yardımcıları
def last(kind, f):
    return MAIN.last(kind, f)


def section(f):
    c = last("section", f)
    return c["name"] if c else "hook"


def loops_done(f):
    """HIZLAN bölümünde f anına kadar tamamlanan tur sayısı ve içinde bulunulan turun oranı."""
    done, frac = 0, 0.0
    for c in MAIN:
        if c.kind != "loops" or c.frame > f:
            continue
        n, a, b = c["passes"], c.frame, c["end"]
        if f >= b:
            done += n
        else:
            pos = (f - a) / ((b - a) / n)
            done += int(pos)
            frac = pos % 1
    return done, frac


def game_frame(f):
    sec_ = section(f)
    if sec_ in ("hook", "realtime", "loop"):
        return game_g(f)
    g0 = game_g(at(3))                       # donma karesi
    if sec_ == "speedup":
        return (g0 + loops_done(f)[0]) % CYCLE
    return g0


def clamp01(x):
    return max(0.0, min(1.0, x))


def budget_segments(f):
    sec_ = section(f)
    if sec_ == "twist":
        c = last("heavy", f)
        total = sum(HEAVY_MS) * clamp01((f - c.frame) / (c["end"] - c.frame))
        return _split(total, HEAVY_MS), None
    if sec_ == "speedup":
        _, frac = loops_done(f)
        total = BUDGET * frac
        segs = _split(total, SLICE_MS)
        return segs, min(3, len([s for s in segs if s[0] > 0]) - 1) if total > 0 else 0
    segs, cur = [], None
    for i in range(4):
        c = None
        for cc in MAIN:
            if cc.kind == "slice" and cc["index"] == i and cc.frame <= f:
                c = cc
        if c is None:
            break
        k = clamp01((f - c.frame) / (c["end"] - c.frame))
        segs.append((SLICE_MS[i] * k, SLICE_ROLES[i]))
        cur = i
    return segs, cur


def _split(total, parts):
    out, left = [], total
    for ms, role in zip(parts, SLICE_ROLES):
        take = min(ms, left)
        if take <= 0:
            break
        out.append((take, role)); left -= take
    if left > 1e-9:  # HEAVY toplamını aşan kısım son dilime
        out[-1] = (out[-1][0] + left, out[-1][1])
    return out


# ---- yazı kutusu: kelimeler vuruştan başlayarak 8 karede bir belirir
def _is_hi(w, hi):
    strip = lambda s: s.strip(".,?!:")
    return any(w == h or strip(w) == strip(h) for h in hi)


@safe_zone.tracked("yazı kutusu")
def draw_textbox(img, f):
    c = last("text", f)
    if c is None or not c["lines"]:
        return
    ix0, iy0, ix1, iy1 = y2k_window(img, p, BOX)
    lines = c["lines"]
    keep_words = sum(len(l.split()) for l in lines[:c.data.get("keep", 0)])
    total = sum(len(l.split()) for l in lines)
    age = f - c.frame
    shown = total if c.data.get("instant") else keep_words + age // WORD_STEP + 1
    idx = 0
    for li, line in enumerate(lines):
        x = ix0 + 6
        y = iy0 + 1 + li * 18
        for w in line.split():
            if idx < shown:
                wage = age - (idx - keep_words) * WORD_STEP
                fresh = not c.data.get("instant") and idx >= keep_words and wage < 4
                col = p["accent"] if _is_hi(w, c.data.get("hi", [])) else p["light"]
                draw_text(img, (x, y - (1 if fresh else 0)), w, p["glow"] if fresh else col, "title", 16)
            x += text_width(w, "title", 16) + 5
            idx += 1


# ---- bölüm başlığı kartı (32 punto): bölüm başında 1 vuruş
@safe_zone.tracked("bölüm başlığı")
def draw_title_card(img, f):
    c = last("chapter", f)
    if c is None or c["number"] is None or section(f) == "speedup":
        return
    age = f - c.frame
    if age >= 30:
        return
    text = c["title"]
    tw = text_width(text, "title", 32)
    pop = -2 if age < 3 else (-1 if age < 6 else 0)
    layer = img.copy()
    draw_text(layer, (W // 2 - tw // 2, TITLE_Y + pop), text, p["accent"], "title", 32,
              outline=p["bg0"], shadow=p["main"])
    if age > 20:  # son 10 karede Bayer desenle dağıl
        k = (age - 20) / 10
        yy, xx = np.mgrid[0:H, 0:W]
        keep = BAYER4[yy % 4, xx % 4] >= k
        layer = Image.fromarray(np.where(keep[..., None], np.array(layer), np.array(img)).astype(np.uint8))
    img.paste(layer)


@safe_zone.tracked("süre çubuğu")
def draw_budget(img, f):
    c = last("budget", f)
    if c is None or not c["on"]:
        return None
    segs, cur = budget_segments(f)
    budget_bar(img, p, segs, max_ms=MAX_MS, overflow=True, xy=BAR_XY, w=BAR_W,
               budget_ms=BUDGET, tag="temsili")
    draw_text(img, (BAR_XY[0], BAR_XY[1] + 11), "0", p["light"], "title", 16, outline=p["bg0"])
    if section(f) == "speedup":
        done, _ = loops_done(f)
        text = f"DÖNGÜ {done + 1}"
        tw = text_width(text, "title", 16) + 8
        x1, y0 = (SAFE[2], 219) if SAFE_L else (W - 16, 179)
        ImageDraw.Draw(img).rectangle((x1 - tw, y0, x1, y0 + 20), fill=p["bg0"], outline=p["mid"])
        draw_text(img, (x1 + 4 - tw, y0 + 1), text, p["accent"], "title", 16)
    return cur


def draw_chapter(img, f, cur):
    if section(f) == "speedup" and cur is not None:
        n, t = CHAPTERS[cur]
    else:
        c = last("chapter", f)
        if c is None or c["number"] is None or section(f) in ("hook", "realtime", "loop", "twist"):
            return
        n, t = c["number"], c["title"]
    if SAFE_L:   # yazı kutusu ile süre çubuğu arası, solda ("temsili" notu sağda)
        chapter_tag(img, p, n, t, xy=(SAFE[0], 165))
    else:
        chapter_tag(img, p, n, t, xy=(6, H - 6 - HUD_H - 2))


@safe_zone.tracked("filigran")
def draw_watermark(img):
    t = "@Gwynbleiddev"
    tw = text_width(t, "body", 16)
    x1 = SAFE[2] - 1 if SAFE_L else W - 6
    draw_text(img, (x1 - tw, WATERMARK_Y), t, p["light"], "body", 16, outline=p["bg0"])


# ---- bölümlere özel katmanlar
def mascot_box(g):
    x0, y0 = to_screen(MASCOT_X, mascot_top(g))
    return (x0 - 2, y0, x0 + 33, y0 + 47)


def bat_box(g):
    bx, by = bat_pos(g)
    x, y = to_screen(bx, by)
    return (x - 17, y - 11, x + 16, y + 10)


def draw_update_overlays(img, f, g):
    if not (at(5) <= f < at(7)):
        return
    mx0, my0, mx1, my1 = mascot_box(g)
    cx = (mx0 + mx1) // 2
    if MAIN.last("hitbox", f) is not None:
        blink = (f // 8) % 2 == 0
        hitbox_outline(img, p, (mx0, my0, mx1, my1), blink)
        hitbox_outline(img, p, bat_box(g), blink)
    if MAIN.last("arrow_v", f) is not None:
        vector_arrow(img, p, (cx + 6, my0 + 4), ARROW_V, "HIZ")
    if MAIN.last("arrow_g", f) is not None:
        # sağ yanda, aşağı: alttaki bölüm etiketine çarpmasın
        vector_arrow(img, p, (mx1 + 5, my0 + (2 if SAFE_L else 6)), ARROW_G, "YERÇEKİMİ", role="main2")
    if MAIN.last("bubble", f) is not None:
        x, y = to_screen(*bat_pos(g))
        if SAFE_L:
            thought_bubble(img, p, "HEDEF: OYUNCU", (x + 8, y - 6), box_xy=(150, 226), max_w=84)
        else:
            thought_bubble(img, p, "HEDEF: OYUNCU", (x + 4, y - 12))


def draw_input_overlays(img, f):
    if not (at(4) <= f < at(5)):
        return
    kc = last("key", f)
    pressed = kc is not None and f - kc.frame < 24
    key_icon(img, p, KEY_XY[0], KEY_XY[1], "Z", pressed=pressed)
    if last("callout", f) is not None:
        callout_label(img, p, "TUŞ: ZIPLA", CALLOUT_TARGET, box_xy=CALLOUT_BOX)


@safe_zone.tracked("TEKRAR şeması")
def strip_cards(img, f, g):
    """Takılma: ekrana aynı (eski) kare iki kez gelir."""
    if last("strip", f) is None or section(f) != "twist":
        return
    thumb = scene(g).crop(STRIP_CROP).resize((60, STRIP_H), Image.NEAREST)
    d = ImageDraw.Draw(img)
    xa, xb = STRIP_XS
    for i, (x, label) in enumerate(((xa, "16,7 ms"), (xb, "33,3 ms"))):
        y = STRIP_Y
        d.rectangle((x - 2, y - 2, x + 61, y + STRIP_H + 1), fill=p["bg0"], outline=p["main2"] if i else p["mid"])
        img.paste(thumb, (x, y))
        draw_text(img, (x + 30 - text_width(label, "title", 16) // 2, y + STRIP_H + 2), label, p["light"], "title", 16,
                  outline=p["bg0"])
    t = "TEKRAR"
    tw = text_width(t, "title", 16) + 8
    ty = STRIP_TAG_Y
    d.rectangle((xb + 30 - tw // 2, ty, xb + 30 + tw // 2, ty + 20), fill=p["main2"], outline=p["bg0"])
    draw_text(img, (xb + 34 - tw // 2, ty + 1), t, p["light"], "title", 16)
    ay = STRIP_Y + STRIP_H // 2                                              # ok: 1. kareden 2.ye
    ImageDraw.Draw(img).line((xa + 64, ay, xb - 8, ay), fill=p["light"])
    ImageDraw.Draw(img).polygon([(xb - 8, ay - 4), (xb - 3, ay), (xb - 8, ay + 4)], fill=p["light"])


def glitch_shift(img, f):
    """Glitch cue'sundan sonraki 12 karede yatay şeritler kayar (deterministik)."""
    age = MAIN.age("glitch", f)
    if age >= 12:
        return img
    arr = np.array(img)
    rng = np.random.default_rng(f)
    for _ in range(5):
        y0 = int(rng.integers(30, H - 40)); h = int(rng.integers(3, 14))
        arr[y0:y0 + h] = np.roll(arr[y0:y0 + h], int(rng.integers(-12, 13)), axis=1)
    return Image.fromarray(arr)


def main_frame(f):
    """Ana bölümün f. karesi (yerel). v1'in frame() fonksiyonu, değişmeden."""
    sec_ = section(f)
    g = game_frame(f)
    if at(7) <= f < at(9):                        # ÇİZ: arka tampon katman katman
        k = len(MAIN.between("layer", 0, f + 1))
        img = Image.new("RGB", (W, H), p["bg0"])
        img.paste(scene(g, k).crop(BUF), BUF[:2])
        buffer_frame(img, p, BUF, "ARKA TAMPON")
    else:
        img = scene(g).copy()
        sw = last("swap", f)
        if sw is not None and sec_ not in ("twist", "speedup", "realtime", "loop") and f - sw.frame < 30:
            back = Image.new("RGB", (W, H), p["bg0"])
            back.paste(scene(g).crop(BUF), BUF[:2])
            k = (f - sw.frame) / 30
            img = pixel_wipe(back, img, ease_in_out(k))
            # etiket geçişin üstünde, keskin: yarıya kadar arka, sonra ön tampon
            buffer_frame(img, p, BUF, "ARKA TAMPON" if k < 0.5 else "ÖN TAMPON")
        if at(9) <= f < at(10) and (sw is None or f - sw.frame >= 30):
            buffer_frame(img, p, BUF, "ÖN TAMPON")
    draw_input_overlays(img, f)
    draw_update_overlays(img, f, g)
    strip_cards(img, f, g)
    draw_title_card(img, f)
    cur = draw_budget(img, f)
    draw_textbox(img, f)
    b = last("badge", f)
    if b:
        hud_badge(img, p, b["text"], b["icon"], xy=BADGE_XY)
    fc = last("fps", f)
    if fc and fc["value"]:
        fps_counter(img, p, fc["value"], xy=FPS_XY)
    draw_chapter(img, f, cur)
    draw_watermark(img)
    x2 = last("x2", f)
    if x2 is not None and sec_ == "speedup" and f - x2.frame < 24:
        x2_flash(img, p, (f - x2.frame) / 24, center=X2_CENTER)
    return glitch_shift(img, f)


# ---- INTRO: oyun 3 kez takılır, fps sayacı düşer; başlık en baştan ekranda
@safe_zone.tracked("intro başlığı")
def draw_intro_title(img, f):
    c = CUES.last("intro_title", f)
    y = INTRO_TITLE_Y
    lines = c["lines"]
    if INTRO_MAX_W:  # v3: kutuya sığmayan satırı kelimelere böl ("Oyunlar neden" 226 px > 223)
        lines = [w for l in lines for w in ([l] if text_width(l, "title", 32) <= INTRO_MAX_W else l.split())]
    for line in lines:
        words = line.split()
        x = W // 2 - text_width(line, "title", 32) // 2
        for w in words:
            col = p["accent"] if _is_hi(w, c["hi"]) else p["light"]
            draw_text(img, (x, y), w, col, "title", 32, outline=p["bg0"], shadow=p["main"])
            x += text_width(w + " ", "title", 32)
        y += 36
    sub = CUES.last("intro_sub", f)
    if sub is not None:
        pop = -1 if f - sub.frame < 4 else 0
        draw_text(img, (W // 2, y + 10 + pop), sub["text"], p["light"], "title", 16,
                  outline=p["bg0"], center=True)


def intro_fps(f):
    """Takılma anında (ve sonraki 6 karede) sayaç 12'ye düşer, bordo yanar."""
    for h, n in HITCHES:
        if h <= f < h + n + 6:
            return 12
    return 60


def intro_frame(f):
    img = scene(intro_g(f)).copy()
    draw_intro_title(img, f)
    w = text_width("60 FPS", "title", 16) + 8
    fps_counter(img, p, intro_fps(f), xy=INTRO_FPS_XY)   # v2: sağ alt, imzanın üstü; v3: sağ üst
    draw_watermark(img)
    return img


# ---- OUTRO: oyun dither ile kararır, Y2K pencere pixel_wipe ile açılır
OUTRO_TITLE, OUTRO_SUB, OUTRO_HI = "Gwynbleiddev", "Oyunların perde arkası için takip et.", ("takip et.",)
OUTRO_DARK = 0.75     # en fazla piksellerin %75'i bg0 olur: oyun arkada sezilir


def outro_expression(o):
    if o < 56:
        return "idle"
    if o < 62:
        return "blink"
    return "smirk" if o >= 72 else "idle"


def outro_frame(f):
    o = f - INTRO - TOTAL
    g = game_g(TOTAL + o)                  # oyun gerçek hızda akmaya devam eder
    bg = np.array(scene(g))
    yy, xx = np.mgrid[0:H, 0:W]
    k = OUTRO_DARK * ease_out(clamp01(o / 24))
    dark = BAYER4[yy % 4, xx % 4] < k      # yalnız palet renkleri: piksel ya oyun ya bg0
    bg[dark] = p["bg0"]
    base = Image.fromarray(bg.astype(np.uint8))
    c = CUES.last("outro_open", f)
    if c is None:
        return base
    win = outro_window(OUTRO_TITLE, OUTRO_SUB, outro_expression(o), p=p, size=(W, H),
                       hi=OUTRO_HI, base=base, area=OUTRO_AREA)
    kk = clamp01((f - c.frame) / (c["end"] - c.frame))
    return pixel_wipe(base, win, ease_in_out(kk)) if kk < 1 else win


def frame(f):
    """Tam videonun f. karesi (0..FULL-1)."""
    if f < INTRO:
        return intro_frame(f)
    if f < INTRO + TOTAL:
        return main_frame(f - INTRO)
    return outro_frame(f)


# ---- çıktı
PREVIEW_V2 = [("intro: ilk kare", 0), ("intro: takılma 1", 36), ("intro: sıçrama sonrası", 48),
              ("intro: alt yazı", at(1, 2) + 2), ("intro: takılma 3", 180), ("intro: son kare", INTRO - 1),
              ("ana: ilk kare", INTRO), ("outro: kararma", INTRO + TOTAL + 12),
              ("outro: açılış", INTRO + TOTAL + 22), ("outro: idle", INTRO + TOTAL + 45),
              ("outro: blink", INTRO + TOTAL + 58), ("outro: son kare (smirk)", FULL - 1)]
PREVIEW = [(n, f + INTRO) for n, f in [("hook", 40), ("dondur", at(3, 3)), ("girdi", at(4, 1) + 6), ("güncelle", at(6, 2)),
           ("çiz: 3 katman", at(7, 2) + 4), ("çiz: arayüz", at(8, 3)), ("göster: wipe", at(9) + 14),
           ("göster", at(9, 3)), ("twist", at(10, 1)), ("twist: tekrar", at(10, 3) + 4),
           ("takılma", at(11, 1)), ("hızlan: x2", at(12) + 5), ("hızlan 30x", at(14, 1) + 3),
           ("hızlan 15x", at(15, 3)), ("gerçek hız", at(16) + 90), ("180 kare", at(16) + 180 + 40),
           ("loop: son kare", TOTAL - 1), ("loop: ilk kare", 0)]]   # ana bölüm (v1 önizlemesi)


def tracked_frame(f):
    """frame(f) + güvenli alan kaydı (yazı/HUD öğelerinin kutuları)."""
    safe_zone.begin_frame(f)
    try:
        return frame(f)
    finally:
        safe_zone.end_frame()


def preview(items=None, name=None):
    """Önizleme sayfası + '_safe' kopyası (güvenli kutu çizgisi, kapalı alanlar koyu bant;
    sadece kontrol için, final render'a girmez). Sonunda güvenli alan uyarılarını yazar."""
    items = items or (PREVIEW_V2 + PREVIEW if SAFE_L else PREVIEW_V2)
    name = name or f"preview_{VERSION}"
    safe_zone.reset()
    frames = [(n, f, tracked_frame(f)) for n, f in items]
    outs = []
    for suffix, fx_ in (("", lambda im: im), ("_safe", safe_zone.overlay)):
        tiles = []
        for name_, f, im in frames:
            im = fx_(im)
            card = Image.new("RGB", (im.width, im.height + 22), (14, 14, 16))
            card.paste(im, (0, 0))
            draw_text(card, (2, im.height + 2), f"{name_}  f{f} {f / FPS:.2f}s", (230, 225, 215), "body", 16)
            tiles.append(card)
        cols = 6
        rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
        cw, ch = tiles[0].width + 8, tiles[0].height + 8
        sheet = Image.new("RGB", (cols * cw + 8, len(rows) * ch + 8), (14, 14, 16))
        for r_, row in enumerate(rows):
            for c_, t in enumerate(row):
                sheet.paste(t, (8 + c_ * cw, 8 + r_ * ch))
        out = output_path(f"{VIDEO_ID}/{name}{suffix}_sheet.png")
        sheet.save(out)
        outs.append(out)
        for _, f, im in frames:  # tek tek 2x kareler (yakından bakmak için)
            upscale(fx_(im), 2).save(output_path(f"{VIDEO_ID}/{name}/f{f:04d}{suffix}.png"))
    safe_zone.check(strict="--strict-safe" in sys.argv)
    return outs


def render_video():
    silent = output_path(f"{VIDEO_ID}/video_silent_{VERSION}.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W * K}x{H * K}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
           # 1080x1920 @ 60 fps level 4.1'in sınırını aşar (saniyedeki makroblok); 4.2 gerekir
           "-profile:v", "high", "-level", "4.2", "-movflags", "+faststart", silent]
    safe_zone.reset()
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(FULL):
        pr.stdin.write(crt_finish(upscale(tracked_frame(f), K), K).tobytes())
    pr.stdin.close(); pr.wait()
    # taşma varsa ve --strict-safe verildiyse burada durur: son MP4 üretilmez
    safe_zone.check(strict="--strict-safe" in sys.argv)
    stems = render_audio()
    final = output_path(f"{VIDEO_ID}/{VIDEO_ID}_{VERSION}.mp4")   # eski sürümlerin üzerine yazmaz
    mux(silent, stems["mix"], final)
    return final


def render_audio(out_dir=None):
    out_dir = out_dir or str(Path(output_path(f"{VIDEO_ID}/mix.wav")).parent)
    tl = CUES.to_timeline(AudioTimeline(bus_gain={"music": 0.8, "sfx": 1.0, "ticks": 0.6}, fps=FPS))
    return tl.render_stems(out_dir, FULL, loop=True)


if __name__ == "__main__":
    if "--audio" in sys.argv:
        for k, v in render_audio().items():
            print(k, v)
    elif "--preview" in sys.argv:
        print(preview())
    else:
        print(render_video())
