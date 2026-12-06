"""Video 004: "Vuruş neden sert hissettiriyor?" (hit stop). 50 sn, 9:16, sessiz format.

120 BPM, 30 fps: vuruş = 15 kare, ölçü = 60 kare, 25 ölçü = 1500 kare.
Görüntü ve ses TEK cue listesinden (CUES). Vuruşlar 'hit' cue'larıdır (engine/hit_stop.hit_cue):
ses tarafı aynı cue'dan vuruş sesini ve müzik susmasını, görüntü tarafı HitStop.from_cues ile
donmayı, titremeyi, flaşı ve sarsıntıyı okur. Akış ve kaynaklar: script.md.
Stil v2 + yerleşim v2; render her zaman --strict-safe. Son kare ilk kareye bağlanır (loop).

Kullanım:
  python videos/004_hit_stop/video.py --audio                  # sadece ses (mix.wav + stem'ler)
  python videos/004_hit_stop/video.py --music-demo --phone     # müzik demoları A/B (8 ölçü)
  python videos/004_hit_stop/video.py --preview --strict-safe  # kareler + _safe kopyaları
  python videos/004_hit_stop/video.py --strict-safe            # tam render + ses
  python tools/safe_check.py videos/004_hit_stop/video.py --strict-safe
  python tools/cover.py videos/004_hit_stop/video.py           # kapak
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
from engine.audio import *
from engine.audio.synth import samples, sine, sweep, decay, drive, fade, pulse, lowpass
from engine.pixelkit import output_path
from engine.hit_stop import hit_cue as _hit_cue, HitStop

# Zombiye vuruş: sesi stop_hit (müzikal impact + ete vuruş; metal tıngırtısı yok)
def hit_cue(frame, weight="medium", **kw):
    kw.setdefault("sound", lambda w=weight: stop_hit(w))
    return _hit_cue(frame, weight, material="flesh", **kw)

VIDEO_ID = Path(__file__).resolve().parent.name
COVER_TITLE = "HIT STOP"                 # tools/cover.py kapak başlığı
FPS = 30
BARS = 25
TOTAL = bar(BARS)                        # 1500
ALL = ("music", "sfx", "ticks")


def B(n, b=1):
    """Tablodaki ölçü n (1'den başlar), vuruş b (1-4) -> kare."""
    return bar(n - 1) + beat(b - 1)


# ---------------------------------------------------------------- MÜZİK
# "Durmalı" (stop-time) metal riff, E Frigyen (E-F yarım ses), 120 BPM. Müzik hit stop'u
# anlatır: her vuruşta bütün müzik aynı anda kesilir (hit cue'sunun mute'u), donma boyunca
# yalnız darbe ve kuyruğu duyulur, donma bitince riff ölçü ızgarasındaki yerinden devam eder.
# Varyant A: half-time davul (kick 1, trampet 3). B: düz davul (trampet 2 ve 4).
MUSIC_VARIANT = "B"                      # seçilen: düz davul (demo: --music-demo)
ACCENT_BELL = "x..............."
_ = None
# Lead melodisi (E Frigyen dereceleri, E4 = 0, E5 = 7; _ = sus). Dört ölçülük cümle.
LEAD = [
    (7, _, _, _, 8, _, 7, _, 5, _, _, _, 4, _, _, _),    # Em: E5 F5 E5 C5 B4 (E-F vurgusu)
    (5, _, _, _, 4, _, 3, _, 1, _, _, _, 0, _, _, _),    # F : C5 B4 A4 F4 E4
    (0, _, 1, _, 3, _, 4, _, 7, _, _, _, _, _, _, _),    # Em: E4 F4 A4 B4 E5 (yükselir)
    (6, _, _, _, 5, _, 4, _, 3, _, _, _, 1, _, _, _),    # D : D5 C5 B4 A4 F4 -> E'ye çeker
]
LEAD_END = (7, _, _, _, _, _, _, _, _, _, _, _, _, _, _, _)     # 25: E5 uzun, çözülme
CHORD_CYCLE = ("Em", "F", "Em", "D")
TREMOLO_FRAMES = 30                      # 16-17: donma bitince lead 1 sn sönerek titrer


def metal_bars(variant=None, n=BARS):
    """Ölçü listesi (ölçü numaraları senaryodakiyle aynı; m = ölçü). Duruşlar burada değil,
    CUES'taki hit cue'larının mute'unda."""
    drum = "half" if (variant or MUSIC_VARIANT) == "A" else "straight"
    out = []
    for i in range(n):
        m = i + 1
        k = (m - 11) % 4                 # 11'de (HIT STOP) ilerleme ve lead cümlesi Em'den başlar
        ch = CHORD_CYCLE[i % 4] if m < 11 else CHORD_CYCLE[k]
        lead = LEAD[k] if (11 <= m <= 17 or m in (20, 21)) else None
        if m in (3, 4):                  # donmasız: riff akar, vurgu yok, bilerek yavan
            out.append(Bar(drum, ch, mute=("pad",)))
        elif m == 1:                     # kare 0: dev vuruşun çanı, riff hemen başlar
            out.append(Bar(drum, ch, patterns={"bell": ACCENT_BELL}))
        elif m == 11:                    # nakarat: lead ilk kez girer, çanla
            out.append(Bar(drum, ch, patterns={"bell": ACCENT_BELL}, melody=lead))
        elif m in (22, 23):              # incelir: sadece koro pedi (+ soru blip'i, cue)
            out.append(Bar("pad", ch))
        elif m == 24:                    # E'ye çözülür (majör, son akor): ped + çan
            out.append(Bar("pad", "E", patterns={"bell": ACCENT_BELL}))
        elif m == 25:                    # E pedalında riff + uzun E5, sonda trampet dolgusu:
            out.append(Bar(drum, "E5", melody=LEAD_END,     # döngüde kare 0'daki dev vuruşa bağlanır
                           patterns={"snare": "....x.......x.xx"}))
        else:
            out.append(Bar(drum, ch, melody=lead))
    return out


def music(variant=None, bars=BARS):
    """Müzik bus'ı. Lead ayrı çizilir: 16-17'de (TİTREME) donma bitince sönerek titrer
    ('hit_rattle' cue'larından). Bant durması (7-8) 'tape_stop' cue'sundan okunur."""
    from dataclasses import replace
    bl = metal_bars(variant, bars)
    kw = dict(bpm=120, key="E", mode="phrygian")
    loop = bars == BARS
    x = Song([replace(b, mute=tuple(b.mute) + ("lead",)) for b in bl], **kw).render(loop=loop)
    if any(b.melody for b in bl):
        ld = Song([replace(b, play=("lead",)) for b in bl], **kw).render(loop=loop)
        for c in CUES:
            if c.kind == "hit_rattle" and c.frame < bar(bars):
                h = next(h for h in CUES if h.kind == "hit" and h.frame == c.frame)
                ld = instruments.tremolo(ld, frame_to_sample(c.frame + h["frames"]),
                                         frame_to_sample(TREMOLO_FRAMES), rate=(16.0, 4.0), depth=(1.0, 0.15))
        x = x + ld
    for c in CUES:
        if c.kind == "tape_stop" and c.frame < bar(bars):
            x = fx.tape_stop(x, frame_to_sample(c.frame), (c["until"] - c.frame) / FPS, tail_silence=False)
    return x


# ---------------------------------------------------------------- VİDEOYA ÖZEL SESLER
def giant_impact():
    """HIT STOP başlığının dev vuruşu: en büyük impact (alt oktavlı) + ete vuruş."""
    return stop_hit("giant")


def stop_hit(weight):
    """Durmalı vuruş: müzik kesilir, yalnız bu duyulur. Müzikal impact (bas güm, ağırda
    alt oktav) + ete vuruş (tok, metal tıngırtısı yok)."""
    imp = instruments.impact(weight)
    flesh = sfx.hit_impact("heavy" if weight == "giant" else weight, material="flesh")
    x = np.zeros(max(len(imp), len(flesh)))
    x[:len(imp)] += imp * 0.8
    x[:len(flesh)] += flesh * 0.7
    return x / np.max(np.abs(x))


def intro_stab():
    """Kare 0: dev vuruş (impact + çan + koro stab). Sessiz giriş yok; döngüde son ölçü
    buraya bağlanır."""
    n = samples(1.4)
    x = np.zeros(n)
    imp = instruments.impact("giant")
    x[:len(imp)] += imp * 0.9
    for midi, g in ((64, 0.35), (71, 0.2)):                       # E4 + B4 çan
        x += instruments.bell(midi_to_hz(midi), n) * g
    stab = instruments.choir_pad([midi_to_hz(m) for m in (52, 55, 59, 64)], samples(0.6), attack=0.01,
                                 release=0.45)
    x[:len(stab)] += stab * 0.35
    return fade(x / np.max(np.abs(x)), 0.0005, 0.05)


def question_blip():
    """Soru: iki blip, ikincisi yukarı (Türkçe soru tonlaması gibi)."""
    return np.concatenate([sfx.blip(660), np.zeros(samples(0.08)), sfx.blip(990)])


# ---------------------------------------------------------------- AĞIR ÇEKİM (7-8)
SLOW_STEP = 8                            # bir 60 fps oyun karesi 8 video karesinde gösterilir
SLOW_GAME = 8                            # donma: 8 oyun karesi (60 fps)
SLOW_HIT = B(7) + 24                     # 384: çarpma (öncesi 4 kat ağır çekimde savurma)
SLOW_FREEZE = SLOW_GAME * SLOW_STEP      # 64 video karesi
SLOW_RELEASE = SLOW_HIT + SLOW_FREEZE    # 448: bas açılır


def slow_ticks():
    """Her oyun karesinde bir tık: sabit hızlı click_train (saniyede 30/8 tık = 8 karede bir).
    Görüntüdeki sayaç da aynı tık listesinden (tick_cues) okunur."""
    n = samples(SLOW_FREEZE / FPS)
    return click_train(rate=np.full(n, FPS / SLOW_STEP))


SLOW_AUDIO, SLOW_STARTS = slow_ticks()
assert len(SLOW_STARTS) == SLOW_GAME


# ---------------------------------------------------------------- CUE LİSTESİ
def T(frame, text):
    return cue(frame, "text", sound=None, text=text)


def plain_hit(frame):
    """Donmasız vuruş (3-4): donma yok, titreme/flaş yok, müzik durmaz; sadece ince tık."""
    return hit_cue(frame, "light", frames=0, sound=lambda: sfx.tick(7), gain=0.5, mute=0, plain=True)


CUES = Cues([
    cue(0, "music", sound=music, bus="music"),
    cue(0, "intro_stab", sound=intro_stab, gain=1.0),
    # 1-2: hook
    T(0, "Bu vuruş neden bu kadar sert hissettiriyor?"),
    hit_cue(2, "medium"),
    hit_cue(B(2) + 4, "heavy"),
    T(B(2, 3), "Cevap, vuruştan sonraki o minik anda."),
    # 3-4: donma kapalı
    cue(B(3), "pill", sound=None, text="DONMA: KAPALI", on=False),
    T(B(3), "Önce donmadan vuralım."),
    plain_hit(B(3, 3)),
    T(B(4), "Değdi mi? Pek anlaşılmıyor."),
    plain_hit(B(4, 3)),
    # 5-6: donma açık (1 vuruş boşluk)
    cue(B(5), "pill", sound=None, text="DONMA: AÇIK", on=True),
    T(B(5), "Şimdi aynı vuruş, ama oyun bir an donuyor."),
    hit_cue(B(5, 3), "heavy", mute=beat(1)),
    T(B(6), "Fark ettin mi?"),
    hit_cue(B(6, 3), "heavy", mute=beat(1)),
    # 7-8: ağır çekim, 8 oyun karesi = 64 video karesi; her oyun karesinde tık; sonra bas
    T(B(7), "Yavaşlatalım: oyun 8 kare duruyor."),
    cue(B(7), "tape_stop", sound=None, until=SLOW_HIT),           # müzik yavaşlayıp durur
    hit_cue(SLOW_HIT, "heavy", frames=SLOW_FREEZE, slow=SLOW_STEP, sound=None, mute=SLOW_FREEZE),
    cue(SLOW_HIT, "slow_ticks", sound=SLOW_AUDIO, bus="ticks", gain=1.0),
    *tick_cues(SLOW_STARTS, SLOW_HIT, kind="count"),
    cue(SLOW_RELEASE, "bass_open", sound=lambda: instruments.impact("heavy"), gain=1.0,
        mute=B(8, 3) - SLOW_RELEASE),                              # riff bir sonraki vuruşta döner
    T(B(8), "Saniyenin küçücük bir parçası."),
    # 9: normal hız, peş peşe iki vuruş
    T(B(9), "Gözün yakalamıyor ama vuruşu hissediyorsun."),
    hit_cue(B(9) + 6, "medium"),
    hit_cue(B(9, 3) + 6, "medium"),
    # 10: donmuş kare + odak karartma; 3. vuruşta 1 vuruş tam sessizlik
    T(B(10), "Bunun bir adı var:"),
    hit_cue(B(10) + 6, "medium", frames=B(11) - B(10) - 6, slow=9, mute=6, hold=True),
    cue(B(10, 3), "silence", sound=None, mute=beat(1), mute_buses=ALL),
    # 11: HIT STOP
    hit_cue(B(11), "heavy", sound=giant_impact, title=True),
    cue(B(11), "title", sound=None, lines=("HIT", "STOP")),
    T(B(11), "Yani: vuruşta donma."),
    # 12-13: iki taraf (havada)
    cue(B(12), "chapter", sound=None, number=1, text="İKİ TARAF"),
    T(B(12), "Sadece düşman değil, sen de donuyorsun."),
    hit_cue(B(12, 3), "heavy", air=True),
    T(B(13), "Böylece vuruş ağırlık kazanıyor."),
    hit_cue(B(13, 3), "heavy", air=True),
    # 14-15: güç (iki kat ağır çekim: 1 video karesi = 1 oyun karesi, 60 fps)
    cue(B(14), "chapter", sound=None, number=2, text="GÜÇ"),
    T(B(14), "Vuruş ne kadar güçlüyse..."),
    hit_cue(B(14, 2), "light", frames=8, power=True),
    T(B(15), "...oyun o kadar uzun duruyor."),
    hit_cue(B(15), "medium", frames=12, power=True),
    hit_cue(B(15, 3), "heavy", frames=16, power=True),
    # 16-17: titreme (8 adımda sönen, 24 karede gösterilir)
    cue(B(16), "chapter", sound=None, number=3, text="TİTREME"),
    T(B(16), "Vurulan da titriyor: önce sert, sonra hafif."),
    hit_cue(B(16, 2), "heavy", frames=24, slow=3, shake_amp=4),
    cue(B(16, 2), "hit_rattle", sound=lambda: sfx.hit_rattle(0.8), gain=0.8),
    T(B(17), "Bu, şok hissi veriyor."),
    hit_cue(B(17, 2), "heavy", frames=24, slow=3, shake_amp=4),
    cue(B(17, 2), "hit_rattle", sound=lambda: sfx.hit_rattle(0.8), gain=0.8),
    # 18-19: ses (önce sıfır ses, sonra tam)
    cue(B(18), "chapter", sound=None, number=4, text="SES"),
    T(B(18), "Bir de ses var."),
    hit_cue(B(18, 3), "heavy", sound=None, mute=beat(1), mute_buses=ALL),
    T(B(19), "Ses tasarımcısına göre: hissin üçte biri ses."),
    hit_cue(B(19, 3), "heavy"),
    # 20-21: yavaş, peş peşe; her donmada amber kıvılcım
    T(B(20), "Bir dahaki sert vuruşta dikkat et."),
    hit_cue(B(20) + 8, "medium", amber=True),
    hit_cue(B(20, 3) + 8, "medium", amber=True),
    T(B(21), "O minik durmayı artık hep göreceksin."),
    hit_cue(B(21) + 8, "medium", amber=True),
    hit_cue(B(21, 3) + 8, "heavy", amber=True),
    # 22-23: soru
    cue(B(22), "question", sound=question_blip, gain=0.6),
    T(B(22), "Sence en tok vuruş hangi oyunda?"),
    T(B(23), "Yorumlara yaz."),
    # 24-25: kapanış
    cue(B(24), "outro", sound="chime", gain=0.8),
    T(B(24), "Oyunların perde arkası için takip et."),
])


def _tag():
    """--tag NAME: çıktılar NAME alt klasörüne ve _NAME ekiyle yazılır (eskisinin üstüne yazmaz)."""
    return sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else None


def _out(name):
    t = _tag()
    return output_path(f"{VIDEO_ID}/{t}/{name}" if t else f"{VIDEO_ID}/{name}")


def build_timeline():
    return CUES.to_timeline(AudioTimeline(bus_gain={"music": 0.7, "sfx": 1.0, "ticks": 0.6}, fps=FPS))


DEMO_BARS = 8


def music_demo_timeline(variant):
    """Müzik demosu: ilk 8 ölçü, videonun CUES'u (vuruşlar, duruşlar, bant durması) ile;
    müzik cue'su yalnız 'variant' ile değişir."""
    n = bar(DEMO_BARS)
    items = [c for c in CUES if c.frame < n and c.kind != "music"]
    items.append(cue(0, "music", sound=lambda: music(variant, DEMO_BARS), bus="music"))
    return Cues(items).to_timeline(AudioTimeline(bus_gain={"music": 0.7, "sfx": 1.0, "ticks": 0.6}, fps=FPS))


def render_music_demos(phone=False):
    """output/004_hit_stop/music_demo_A.wav, _B.wav (+ phone_sim/ kopyaları). Var olanın
    üstüne yazmaz: dosyalar varsa _v2, _v3 ... eki alır."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
    from audio_demo import phone_sim
    out = {}
    k = 1
    while any(Path(output_path(f"{VIDEO_ID}/{d}music_demo_{v}{'' if k == 1 else f'_v{k}'}.wav")).exists()
              for v in "AB" for d in ("", "phone_sim/")):
        k += 1                                           # var olanın üstüne yazma: _v2, _v3 ...
    sfx_ = "" if k == 1 else f"_v{k}"
    for v in ("A", "B"):
        path = output_path(f"{VIDEO_ID}/music_demo_{v}{sfx_}.wav")
        phone_path = output_path(f"{VIDEO_ID}/phone_sim/music_demo_{v}{sfx_}.wav")
        res = music_demo_timeline(v).render(bar(DEMO_BARS))
        out[v] = (write_wav(path, res["mix"]), res)
        if phone:
            write_wav(phone_path, phone_sim(res["mix"]))
    return out


def render_audio(out_dir=None):
    out_dir = out_dir or str(Path(_out("mix.wav")).parent)
    return build_timeline().render_stems(out_dir, TOTAL, loop=True)


# ================================================================ GÖRÜNTÜ
import subprocess
from functools import lru_cache
from engine.props import *               # pixelkit + objeler + HUD
from engine import ui_v2, easing, safe_zone, style, race
from engine import hit_stop as hs
from engine.easing import tween, clamp01
from engine.style import STYLE_V2 as S
from engine.safe_zone import SAFE
from engine.tiles.rampart import draw_rampart
from engine.sprites.knight_mascot import draw_knight_attack, draw_knight_idle_sword, H as KH
from engine.sprites.zombie import zombie_frames, zombie_pose, hitbox as zombie_hitbox, FOOT_Y as ZFOOT
from engine.sprites.impact_ring import draw_impact_ring
from engine.sprites.hit_spark import draw_spark, draw_glint
from engine.end_card import outro_window

style.use("v2")
safe_zone.use_layout("v2")
p = pal("blood_coal")
safe_zone.set_accent(p["accent"])
W, H, K = 270, 480, 4

# ---- yerleşim (270x480 tuval)
TEXTBOX = (17, 68, 239, 126)             # TOP_BAND: 2 satırlık yazı kutusu (gölgesiyle 240, 128)
PILL_XY = (17, 138)                      # DONMA: KAPALI / AÇIK
COUNTER_Y = 138                          # ağır çekim kare sayacı (sağda)
SLOWBAR = (120, 164, 238, 184)           # "8 / 60" çubuğu, sayacın altında
POWERBAR = (17, 138, 238, 158)           # 14-15: 8 / 12 / 16 kare çubuğu
QUESTION = (111, 146, 159, 194)          # 22-23: soru paneli
WATERMARK_Y = 452
TITLE_AREA = (17, 80, 240, 164)          # 11: HIT STOP, yazı kutusunun boş yerinde (şövalyenin üstünde değil)
EXIT = S["exit_frames"]
CH_SHOW = 45                             # bölüm etiketi kaç kare görünür (3 öğe kuralı)
OUTRO = B(24)

# ---- oyun dünyası (135x240 oyun pikseli, tuvale 2x büyütülür: şövalye tuvalde 88 px boyunda)
G = 2
GW, GH = W // G, H // G
GROUND = 132                             # surun üst kenarı (tuvalde 264)
KX, KY = 34, GROUND - KH + 1             # şövalye sol üst (ayak tabanı zeminde)
ZX, ZY = 72, GROUND - 1 - ZFOOT          # zombi tuvalinin sol üstü (ayak tabanı zeminde)
AIR = 10                                 # 12-13: havada vuruş yüksekliği (ikisi birlikte)
CONTACT = (ZX + 11, KY + 17)             # bıçağın zombiye değdiği nokta (savurmada kılıç yüksekliği)
KB = {"plain": 3, "light": 4, "medium": 7, "heavy": 10}  # geri itilme (oyun pikseli)
MOON = (114, 110)                        # tuvalde (228, 220): HUD çubuklarının altında, ufka yakın
HITBOX_SPAN = (B(16), B(18))             # hitbox çizgisi yalnızca TİTREME bölümünde

TEXT_CUES = [c for c in CUES if c.kind == "text"]
HIT_CUES = [c for c in CUES if c.kind == "hit"]
HS = HitStop.from_cues(CUES)
SLOW_ZONES = [(B(7), B(9), 1 / 4), (B(14), B(16), 1 / 2)]   # (başlangıç, bitiş, oyun hızı)


def game_rate(f):
    for a, b, r in SLOW_ZONES:
        if a <= f < b:
            return r
    return 1.0


CLOCK = HS.clock(TOTAL, game_rate)       # oyun saati: donmada durur, ağır çekimde yavaşlar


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


TEXTBOX_SPANS = [(0, B(11)), (B(12), OUTRO)]
PILL_SPANS = [(B(3), B(5)), (B(5), B(7))]
SLOW_SPANS = [(SLOW_HIT, B(9))]
POWER_SPANS = [(B(14, 2), B(16))]
QUESTION_SPANS = [(B(22) + 4, OUTRO)]


# ---- aksiyon: her karede şövalye pozu, zombi konumu ve pozu, efektler (oyun saatinden)
def hit_dt(f):
    """En ilgili vuruş ve ona göre oyun saati farkı (dt, oyun karesi; 0 = çarpma/donma).
    Önce yaklaşan vuruş (6 kare içinde), yoksa son vuruş (26 kare içinde)."""
    g = CLOCK[f]
    best = None
    for c in HIT_CUES:
        dt = g - CLOCK[c.frame]
        if c.frame > f and -7 < dt <= 0:
            return c, int(np.floor(dt))
        if c.frame <= f and dt < 26:
            best = (c, int(np.floor(dt)))
    return best or (None, None)


def knockback(c, dt):
    k = KB["plain" if c.data.get("plain") else c["weight"]]
    if dt <= 0:
        return 0
    if dt <= 6:
        return int(round(k * easing.ease_out(dt / 6)))
    if dt <= 10:
        return k
    return int(round(k * max(0.0, 1 - (dt - 10) / 16)))


def jump_height(dt):
    """12-13: hazırlık yerde; savurmayla birlikte ikisi de sıçrar (3 kare), donmada havada
    asılı kalır, sonra 10 karede yere iner."""
    if dt is None or dt <= -3 or dt > 10:
        return 0
    if dt <= 0:
        return int(round(AIR * easing.ease_out((dt + 3) / 3)))
    return int(round(AIR * (1 - (dt / 10) ** 2)))


def in_air_section(f):
    return B(12) <= f < B(14)


@lru_cache(maxsize=None)
def _sky():
    img = Image.new("RGB", (GW, GH), p["bg0"])
    dither_gradient(img, (0, 0, GW, GROUND), p["bg0"], p["night"])
    moon(img, p, MOON[0], MOON[1], 8, body="moon", crater="fang", halo="hair_hi")
    return img


def game_scene(f, hero=True, enemy=True):
    """Oyun karesi (135x240). Döndürür (resim, bilgi). Saldıran (şövalye) ve vurulan (zombi)
    ikisi de donar: pozları oyun saatinden (CLOCK) gelir, donmada saat durur."""
    g = CLOCK[f]
    gi = int(g)
    img = _sky().copy()
    stars(img, p, seed=9, n=28, area=(0, 0, GW, GROUND - 20), t=g / 30)
    draw_rampart(img, p, GROUND)
    c, dt = hit_dt(f)
    hit = c is not None and c.frame <= f                 # çarpma oldu (donma ya da sonrası)
    real = hit and not c.data.get("plain")
    jy = jump_height(dt) if (in_air_section(f) and c is not None and c.data.get("air")) else 0
    # --- zombi: çarpmaya kadar idle; donmada 'hit' + titreme; sonra hit > recover > idle
    zx = ZX + (knockback(c, dt) if c is not None else 0)
    if hit and dt <= 0:
        pose = "hit"
    elif hit:
        pose = zombie_pose(dt - 1)
    else:
        pose = "idle"
    zf = zombie_frames(p, "left")[pose][(gi // 10) % 2 if pose == "idle" else 0]
    if real and HS.flash(f) >= 1:
        zf = hs.flash_sprite(zf, p, 0.25)                # tek kare, seyrek dither: gövde görünür kalır
    sx, sy = HS.shake(f)                                 # titreme: sadece çizim (hitbox sabit)
    sx, sy = sx or sy, 0                                 # zombi yerde de havada da yana titrer
    if enemy:
        img.paste(zf, (zx + sx, ZY - jy + sy), zf)
    if enemy and HITBOX_SPAN[0] <= f < HITBOX_SPAN[1]:
        hitbox_outline(img, p, zombie_hitbox(zx, ZY - jy, "left"), blink=(f // 4) % 2 == 0)
    # --- şövalye
    if hero:
        y = KY - jy
        if c is not None and -6 <= dt <= 6:
            phase = 0 if dt <= -3 else (1 if dt <= 0 else 2)
            draw_knight_attack(img, p, KX, y, phase)
        else:
            blink = (gi // 8) % 24 == 23
            draw_knight_idle_sword(img, p, KX, KY, 0 if blink else (gi // 10) % 2, "blink" if blink else "idle")
    # --- darbe halkası (flaş noktası yalnız 0. karede) + bıçakta parıltı; 20-21'de amber kıvılcım
    if real:
        age = (f - c.frame) // max(1, c.data.get("slow", 1))
        cx, cy = CONTACT[0], CONTACT[1] - jy
        draw_impact_ring(img, p, cx, cy, age)
        if c.data.get("amber"):
            draw_spark(img, p, cx - 3, cy - 2, age, amber=True)
        else:
            draw_glint(img, p, cx - 3, cy - 2, age)
    race.shake(img, *HS.screen(f))
    return img, {"hit": c, "dt": dt}


def scene(f, hero=True):
    g, info = game_scene(f, hero)
    return upscale(g, G), info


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
        age = f - c.frame + (100 if c.frame == 0 else 0)      # hook: kare 0'da yazı tam
        lines = wrap(c["text"], inner[2] - inner[0] - 14, "title", 16)
        if len(lines) > 2:       # metin değişmez: sağ payı 7'den 2 px'e indirerek iki satıra sığdır
            lines = wrap(c["text"], inner[2] - inner[0] - 9, "title", 16)
        assert len(lines) <= 2, f"yazı kutusuna sığmıyor: {c['text']}"
        n = 0
        for i, line in enumerate(lines):
            words = line.split()
            ui_v2.draw_words(layer, p, (inner[0] + 7, inner[1] + 3 + i * 18), words, age - n * 4, step=4)
            n += len(words)
    return draw


def pill_draw(f):
    c = CUES.last("pill", f)
    on = c["on"]
    return lambda l: ui_v2.pill_chip(l, p, PILL_XY[0], PILL_XY[1], c["text"],
                                     "accent" if on else "moon", "bg0", "accent" if on else "mid")


def slow_count(f):
    """Ağır çekim sayacı: kaçıncı oyun karesi (tık cue'larından)."""
    return min(SLOW_GAME, len([c for c in CUES.between("count", SLOW_HIT, f + 1)]))


def counter_draw(f):
    n = max(1, slow_count(f))
    w = text_width(f"KARE {n}", "title", 16) + 14
    return lambda l: hs.frame_counter(l, p, n, (SAFE[2] - 1 - w, COUNTER_Y))


def slowbar_draw(f):
    n = max(1, slow_count(f))
    return lambda l: hs.duration_bar(l, p, SLOWBAR, n, 60, f"{n} / 60", fill="moon", ticks=False,
                                     label_w=text_width("8 / 60", "title", 16))


def power_value(f):
    """14-15: o anki donmanın kaçıncı karesi (60 fps); donma bitince değeri korur."""
    val = 0
    for c in HIT_CUES:
        if c.data.get("power") and c.frame <= f:
            val = min(c["frames"], f - c.frame + 1)
    return val


def powerbar_draw(f):
    v = power_value(f)
    return lambda l: hs.duration_bar(l, p, POWERBAR, v, 16, f"{v} KARE", fill="accent",
                                     label_w=text_width("16 KARE", "title", 16))


def question_draw(layer):
    ui_v2.rounded_panel(layer, p, QUESTION, 4, "night", "moon")
    tw = text_width("?", "title", 32)
    x0, y0, x1, y1 = QUESTION
    draw_text(layer, ((x0 + x1 + 1 - tw) // 2, y0 + 6), "?", p["accent"], "title", 32,
              outline=p["bg0"], shadow=p["main"])


@safe_zone.tracked("filigran")
def draw_watermark(img):
    t = "@Gwynbleiddev"
    draw_text(img, (W - 8 - text_width(t, "body", 16), WATERMARK_Y), t, p["light"], "body", 16, outline=p["bg0"])


def outro_expression(o):
    if 26 <= o < 30 or 64 <= o < 68:
        return "blink"
    return "smirk" if o >= 70 else "idle"


def cover_background(clear=None):
    """tools/cover.py: kapağın arka planı, outro'nun altındaki sahneyle aynı kare.
    clear: başlığın mürekkep kutusu (tuval pikseli). Çevresindeki 4 px içine düşen yıldızlar
    silinir (gökyüzü geri konur); yoksa "S"nin üstündeki yıldız harfi "Š" gibi gösteriyordu."""
    g, _ = game_scene(OUTRO - 1, hero=False, enemy=False)   # kapakta zombi yok: maskotun arkasında leke gibiydi
    if clear:
        x0, y0, x1, y1 = clear[0] - 4, clear[1] - 4, clear[2] + 4, clear[3] + 4
        box = (max(0, x0 // G), max(0, y0 // G), x1 // G + 1, y1 // G + 1)   # oyun pikseli: yıldızın tamamı
        g.paste(_sky().crop(box), box[:2])
    return upscale(g, G)


def outro_frame(f):
    o = f - OUTRO
    base_img = scene(OUTRO - 1, hero=False)[0]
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
    img, info = scene(f)
    # 10: donmuş kare, aksiyon dışı karartılır
    k = ui_v2.focus_k(f, B(10) + 8, B(11) - 6)
    if k:
        ui_v2.focus_dim(img, p, (G * KX - 8, G * (KY - 12), G * (ZX + 24) + 8, G * GROUND), k)
    if B(11) <= f < B(12):                             # büyük başlık: sahne geri çekilir
        ui_v2.focus_dim(img, p, (0, 0, 0, 0), clamp01((f - B(11) + 1) / 6), amount=0.5)
    shake_ = (0, 0)
    # --- yazı/HUD öğeleri (en fazla 3)
    v = visible(f, TEXTBOX_SPANS)
    if v:
        ui_v2.appear(img, textbox_draw(f), *v, name="yazı kutusu")
    v = visible(f, PILL_SPANS)
    if v:
        ui_v2.appear(img, pill_draw(f), *v, name="donma etiketi")
    v = visible(f, SLOW_SPANS)
    if v:
        ui_v2.appear(img, counter_draw(f), *v, name="kare sayacı")
        ui_v2.appear(img, slowbar_draw(f), v[0] - S["stagger"], v[1], name="süre çubuğu")
    v = visible(f, POWER_SPANS)
    if v:
        ui_v2.appear(img, powerbar_draw(f), *v, name="süre çubuğu")
    v = visible(f, chapter_spans())
    if v:
        c = CUES.last("chapter", f)
        ui_v2.appear(img, lambda l: ui_v2.chapter_tag_v2(l, p, c["number"], c["text"]), *v, name="chapter_tag")
    v = visible(f, QUESTION_SPANS)
    if v:
        ui_v2.appear(img, question_draw, *v, name="soru paneli")
    if B(11) <= f < B(12):
        a = f - B(11)
        out = ui_v2.appear(img, lambda l: race.big_title(l, p, list(CUES.last("title", f)["lines"]), a, area=TITLE_AREA),
                           a + 100,
                           f - (B(12) - EXIT) if f >= B(12) - EXIT else None, name="big_title")
        tsx, tsy = (out or {}).get("shake", (0, 0))
        hx, hy = HS.shake(f)                            # başlık da vuruşla titrer
        shake_ = (tsx + G * hx, tsy + G * hy)
        t = CUES.last("text", f)
        tw = text_width(t["text"], "title", 16)
        ui_v2.draw_words(img, p, ((W - tw) // 2, 254), t["text"].split(), a - 10, step=4)
    race.shake(img, *shake_)
    draw_watermark(img)
    return img


def frame(f):
    return outro_frame(f) if f >= OUTRO else main_frame(f)


# ---- çıktı
PREVIEW = [("1 ilk kare", 0), ("1 çarpma", 3), ("2 ağır vuruş", B(2) + 5), ("2 cevap", B(2, 3) + 12),
           ("3 donmasız", B(3, 3) + 1), ("4 kayar", B(4, 3) + 4), ("5 donma açık", B(5, 3) + 1),
           ("6 fark", B(6, 3) + 3), ("7 ağır çekim", SLOW_HIT + 4), ("7 sayaç", SLOW_HIT + 30),
           ("8 bas", SLOW_RELEASE + 6), ("9 peş peşe", B(9) + 7), ("10 donmuş", B(10) + 40),
           ("11 başlık", B(11) + 4), ("11 başlık tam", B(11) + 45), ("12 havada", B(12, 3) + 2),
           ("13 iki taraf", B(13, 3) + 4), ("14 hafif", B(14, 2) + 6), ("15 ağır", B(15, 3) + 14),
           ("16 sert titreme", B(16, 2) + 2), ("17 hafif titreme", B(17, 2) + 20), ("18 sessiz", B(18, 3) + 2),
           ("19 sesli", B(19, 3) + 2), ("20 amber", B(20) + 9), ("21 peş peşe", B(21, 3) + 9),
           ("22 soru", B(22) + 30), ("23 yorum", B(23) + 20), ("24 outro", B(24) + 40), ("25 son kare", TOTAL - 1)]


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
        cols = 8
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
    if Path(final).exists():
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
    stems = render_audio(str(Path(_out("stems/mix.wav")).parent))   # ön dinleme wav'larının üstüne yazmaz
    mux(silent, stems["mix"], final)
    return final


if __name__ == "__main__":
    if "--none" in sys.argv:
        pass
    elif "--music-demo" in sys.argv:
        for v, (pth, _) in render_music_demos(phone="--phone" in sys.argv).items():
            print(v, pth)
    elif "--audio" in sys.argv:
        for k, v in render_audio().items():
            print(k, v)
    elif "--preview" in sys.argv:
        print(preview())
    else:
        print(render_video())
