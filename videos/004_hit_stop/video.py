"""Video 004: "Vuruş neden sert hissettiriyor?" (hit stop). 50 sn, 9:16, sessiz format.

120 BPM, 30 fps: vuruş = 15 kare, ölçü = 60 kare, 25 ölçü = 1500 kare.
Görüntü ve ses TEK cue listesinden (CUES). Vuruşlar 'hit' cue'larıdır (engine/hit_stop.hit_cue):
ses tarafı aynı cue'dan vuruş sesini ve müzik susmasını, görüntü tarafı HitStop.from_cues ile
donmayı, titremeyi, flaşı ve sarsıntıyı okur. Akış ve kaynaklar: script.md.
Stil v2 + yerleşim v2; render her zaman --strict-safe. Son kare ilk kareye bağlanır (loop).

Kullanım:
  python videos/004_hit_stop/video.py --audio                  # sadece ses (mix.wav + stem'ler)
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
from engine.hit_stop import hit_cue, HitStop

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
LEVELS = ["full", "full", "full", "full", "full", "full", "thin", "thin", "full", "fill10",
          "full", "full", "full", "full", "full", "thin", "thin", "thin", "full", "full",
          "full", "thin", "thin", "thin", "build"]
assert len(LEVELS) == BARS


def _chord(i):
    if i < 10:
        return PROGRESSION[i % 4]
    if i == 23:
        return "Dm"                      # kapanış: Dm'ye çözülür
    if i == 24:
        return "A"                       # son ölçü A: başa sarınca ilk ölçünün Dm'sine bağlanır
    return PROGRESSION[(i - 10) % 4]     # 11. ölçüde (HIT STOP) ilerleme Dm'den yeniden başlar


def song_bars():
    out = []
    for i, lv in enumerate(LEVELS):
        ch = _chord(i)
        if lv == "fill10":   # 10. ölçü: 3. vuruş sessiz (cue ile), 4. vuruşta snare dolgusu
            out.append(Bar("thin", ch, patterns={"kick": "x...x...........", "tick": "..x...x.........",
                                                  "snare": "............x.xx"}))
        else:
            out.append(Bar(lv, ch))
    return out


def music():
    return Song(song_bars(), bpm=120).render(loop=True)


# ---------------------------------------------------------------- VİDEOYA ÖZEL SESLER
def giant_impact():
    """HIT STOP başlığının dev vuruşu: ağır vuruş + yavaş sönen alçak gövde (yer sarsılır)."""
    hit = sfx.hit_impact("heavy")
    n = samples(1.0)
    x = np.zeros(n)
    x[:len(hit)] += hit
    x += drive(sine(sweep(70, 32, n), n), 2.5) * decay(n, 0.25) * 0.6
    return fade(x / np.max(np.abs(x)) * 0.75, 0.0005, 0.05)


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
    hit_cue(SLOW_HIT, "heavy", frames=SLOW_FREEZE, slow=SLOW_STEP, sound=None, mute=SLOW_FREEZE),
    cue(SLOW_HIT, "slow_ticks", sound=SLOW_AUDIO, bus="ticks", gain=1.0),
    *tick_cues(SLOW_STARTS, SLOW_HIT, kind="count"),
    cue(SLOW_RELEASE, "bass_open", sound=lambda: sfx.hit_impact("heavy"), gain=1.0),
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
from engine.sprites.chibi_mascot import chibi_frames, draw_attack
from engine.sprites.bat import bat_frames, FLAP_CYCLE
from engine.sprites.hit_spark import draw_spark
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
EXIT = S["exit_frames"]
CH_SHOW = 45                             # bölüm etiketi kaç kare görünür (3 öğe kuralı)
OUTRO = B(24)

# ---- oyun dünyası (90x160 oyun pikseli, tuvale 3x büyütülür: chibi telefonda 72 px boyunda)
G = 3
GW, GH = W // G, H // G
GROUND = 88                              # surun üst kenarı (tuvalde 264)
PX, PY = 18, GROUND - 23                 # chibi sol üst (ayak tabanı zeminde)
BX, BY = PX + 24, GROUND - 13            # yarasa sol üst (kılıcın ucu gövdesine değer)
AIR = 18                                 # havada vuruş yüksekliği
CONTACT = (PX + 26, PY + 15)             # kılıç ile yarasanın değdiği nokta
KB = {"plain": 2, "light": 3, "medium": 5, "heavy": 7}   # geri itilme (oyun pikseli)
MOON = (72, 52)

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


# ---- aksiyon: her karede chibi pozu, yarasa konumu, efektler (oyun saatinden)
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
    return int(round(AIR * max(0.0, 1 - (dt / 11) ** 2))) if dt is not None and abs(dt) <= 11 else 0


def in_air_section(f):
    return B(12) <= f < B(14)


def bat_y(f):
    if B(12) <= f < B(12) + 12:
        return tween(f, B(12), B(12) + 12, BY, BY - AIR, "ease_in_out")
    if B(14) <= f < B(14) + 12:
        return tween(f, B(14), B(14) + 12, BY - AIR, BY, "ease_in_out")
    return BY - AIR if in_air_section(f) else BY


def smear(img, cx, cy):
    """Savurmanın ışık izi: kılıcın geçtiği yay (light), seyrek dither ile."""
    d = ImageDraw.Draw(img)
    for i in range(14):
        a = math.radians(-110 + i * 8)
        r = 13
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
        if (i % 3) != 2:
            d.point((round(x), round(y)), fill=p["light"])
        d.point((round(cx + math.cos(a) * (r - 2)), round(cy + math.sin(a) * (r - 2))), fill=p["moon"])


@lru_cache(maxsize=None)
def _sky():
    img = Image.new("RGB", (GW, GH), p["bg0"])
    dither_gradient(img, (0, 0, GW, GROUND), p["bg0"], p["night"])
    moon(img, p, MOON[0], MOON[1], 8, body="moon", crater="fang", halo="hair_hi")
    return img


def game_scene(f, chibi=True):
    """Oyun karesi (135x240). Döndürür (resim, bilgi)."""
    g = CLOCK[f]
    gi = int(g)
    img = _sky().copy()
    stars(img, p, seed=9, n=28, area=(0, 0, GW, GROUND - 20), t=g / 30)
    draw_rampart(img, p, GROUND)
    c, dt = hit_dt(f)
    air = in_air_section(f)
    # --- yarasa
    by = bat_y(f)
    bx = BX + (knockback(c, dt) if c is not None else 0)
    by += 0 if HS.frozen(f) else (1 if (gi // 6) % 2 else 0)
    sx, sy = HS.shake(f)                             # titreme: sadece çizim (hitbox sabit)
    bat = bat_frames(p)["flap"][FLAP_CYCLE[(gi // 3) % 4]]
    k = HS.flash(f)
    if c is not None and not c.data.get("plain"):
        bat = hs.flash_sprite(bat, p, k)
    img.paste(bat, (bx + sx, by + sy), bat)
    # --- chibi
    if chibi:
        jy = jump_height(dt) if (air and c is not None and c.data.get("air")) else 0
        y = PY - jy
        if B(22) <= f < OUTRO:
            fr = chibi_frames(p)["shrug"][(f // 15) % 2]
            img.paste(fr, (PX, PY), fr)
        elif c is not None and -6 <= dt <= 6:
            phase = 0 if dt <= -3 else (1 if dt <= 0 else 2)
            draw_attack(img, p, PX, y, phase)
            if phase == 1 and dt < 0:
                smear(img, PX + 10, y + 14)
        elif jy:
            fr = chibi_frames(p)["jump_up" if dt < 0 else "fall"][0]
            img.paste(fr, (PX, y), fr)
        else:
            fr = chibi_frames(p)["blink" if (gi // 8) % 24 == 23 else "idle"][0 if (gi // 8) % 24 == 23 else (gi // 10) % 2]
            img.paste(fr, (PX, PY), fr)
    # --- kıvılcım + çarpma flaşı
    if c is not None and c.frame <= f and not c.data.get("plain"):
        age = (f - c.frame) // max(1, c.data.get("slow", 1))
        cx, cy = CONTACT[0], CONTACT[1] - (AIR if c.data.get("air") else 0)
        draw_spark(img, p, cx, cy, age, amber=c.data.get("amber", False))
        hs.impact_flash(img, p, (cx, cy), k, radius=12)
    race.shake(img, *HS.screen(f))
    return img, {"hit": c, "dt": dt}


def scene(f, chibi=True):
    g, info = game_scene(f, chibi)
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
    g, _ = game_scene(OUTRO - 1, chibi=False)
    if clear:
        x0, y0, x1, y1 = clear[0] - 4, clear[1] - 4, clear[2] + 4, clear[3] + 4
        box = (max(0, x0 // G), max(0, y0 // G), x1 // G + 1, y1 // G + 1)   # oyun pikseli: yıldızın tamamı
        g.paste(_sky().crop(box), box[:2])
    return upscale(g, G)


def outro_frame(f):
    o = f - OUTRO
    base_img = scene(OUTRO - 1, chibi=False)[0]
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
        ui_v2.focus_dim(img, p, (G * PX - 8, G * (BY - 8), G * (BX + 28), G * GROUND), k)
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
        out = ui_v2.appear(img, lambda l: race.big_title(l, p, list(CUES.last("title", f)["lines"]), a), a + 100,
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
    elif "--audio" in sys.argv:
        for k, v in render_audio().items():
            print(k, v)
    elif "--preview" in sys.argv:
        print(preview())
    else:
        print(render_video())
