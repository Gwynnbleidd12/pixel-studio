"""sequencer: chiptune step sequencer (davul makinesi + bas + arpej).

STEP SEQUENCER NEDİR? Bir ölçü 16 eşit 'adıma' (step) bölünür. Her enstrüman için
16 karakterlik bir desen yazılır: 'x' = bu adımda çal, '.' = sus.
    kick  "x.......x.x....."   -> 1. ve 9. ve 11. adımda kick
Eski davul makineleri (ve NES müzikleri) tam olarak böyle programlanırdı.

ZAMAN: 120 BPM = dakikada 120 vuruş = vuruş başına 0,5 sn = 15 video karesi.
Bir ölçü 4 vuruş = 60 kare = 2 sn. Bir adım (16'lık nota) 3,75 kare = 6000 örnek.
Adımın kesirli kare düşmesi sorun değil, çünkü konumlar ÖRNEK cinsinden tam sayıyla
hesaplanır (adım * SR * 60 // (BPM * 4)); yuvarlama hatası birikmez.

ARMONİ: D minör, harmonik minör rengi. İlerleme Dm - Bb - Gm - A.
Harmonik minörün imzası A akorundaki C# (Do diyez): normal D minörde C natürel olurdu.
C#, D'ye yarım ses uzaklıkta olduğu için kulak 'eve dönmek istiyor' gerilimini duyar;
o gotik/klasik his buradan gelir. A akoruna G de eklenir (A7), gerilim artar.

ARRANGEMENT: Her ölçü için bir yoğunluk seviyesi seçilir:
  full  : kick, snare, hihat, bas, arpej
  thin  : sadece kick + tik
  break : full çalınır, sonra kekeleme (stutter) ve son vuruşu susturma (drop_beat)
  build : kick + bas + hihat; ardışık build ölçülerinde hihat yoğunluğu her ölçüde 2 katı
          (4 -> 8 -> 16 -> 32 vuruş/ölçü)
"""
from dataclasses import dataclass, field
import numpy as np
from .synth import (SR, FPS, spf, samples, pulse, triangle, sine, noise, adsr, decay, sweep,
                    bitcrush, highpass, drive, fade, midi_to_hz)
from . import fx, sfx

STEPS = 16  # bir ölçüdeki adım sayısı (16'lık notalar)

# Akorlar: (bas kökü MIDI, akor aralıkları yarım ses cinsinden)
# Bas kökleri 55-98 Hz arasında: telefon bunları ancak harmoniklerinden duyar.
CHORDS = {
    "Dm": (38, (0, 3, 7, 12)),    # D F A D      (D2 = 73 Hz)
    "Bb": (34, (0, 4, 7, 12)),    # Bb D F Bb    (Bb1 = 58 Hz)
    "Gm": (43, (0, 3, 7, 12)),    # G Bb D G     (G2 = 98 Hz)
    "A":  (33, (0, 4, 7, 10)),    # A C# E G     (A1 = 55 Hz) harmonik minör: C#
}
PROGRESSION = ("Dm", "Bb", "Gm", "A")

# Seviye başına varsayılan desenler
PATTERNS = {
    "full": {
        "kick":  "x.......x.x.....",
        "snare": "....x.......x...",
        "hihat": "x.x.x.x.x.x.x.x.",
        "bass":  "x..x..x.x..x..x.",   # dörtnala giden 'gallop' ritmi: gotik ve aceleci
        "arp":   "xxxxxxxxxxxxxxxx",
    },
    "thin": {
        "kick":  "x...x...x...x...",
        "tick":  "..x...x...x...x.",
    },
    "build": {
        "kick":  "x...x...x...x...",
        "bass":  "x.x.x.x.x.x.x.x.",
        "hihat": None,                  # None = yoğunluğu build sırasına göre hesapla
    },
}
PATTERNS["break"] = PATTERNS["full"]
ARP_ORDER = (0, 1, 2, 3, 2, 1, 0, 1, 2, 3, 2, 1, 3, 2, 1, 2)  # akor notalarının sırası

GAINS = {"kick": 1.0, "snare": 0.55, "hihat": 0.22, "bass": 0.5, "arp": 0.28, "tick": 0.3}


# ---------------------------------------------------------------- ENSTRÜMANLAR
def kick():
    """Kick: 150 Hz'den 45 Hz'e hızla düşen sinüs ('dum'). Saf sinüs telefonda
    duyulmaz; drive() ile tepeler yuvarlanınca harmonikler doğar ve duyulur.
    Başa 2 ms'lik gürültü 'tık'ı: vuruşun sertliği."""
    n = samples(0.2)
    body = drive(sine(sweep(150, 45, n), n) * decay(n, 0.07), 2.5)
    click = noise(n, 101) * decay(n, 0.002) * 0.5
    return fade(body + click, 0, 0.005)


def snare():
    """Snare: gürültü (teller) + 190 Hz üçgen (davul derisi), hafif bitcrush."""
    n = samples(0.16)
    wires = highpass(noise(n, 102), 1200) * decay(n, 0.05)
    skin = triangle(190, n) * decay(n, 0.03) * 0.7
    return fade(bitcrush(wires + skin, 6), 0, 0.005)


def hihat(length=0.035):
    """Kapalı hihat: çok tiz, çok kısa gürültü."""
    n = samples(length)
    return fade(highpass(noise(n, 103), 7000) * decay(n, 0.01), 0, 0.003)


def bass(freq, n, wave="pulse"):
    """Bas notası. wave='pulse' (duty 0.5, kare) telefonda duyulur;
    'triangle' daha yumuşak ama küçük hoparlörde neredeyse kaybolur."""
    osc = pulse(freq, n, 0.5) if wave == "pulse" else triangle(freq, n)
    return osc * adsr(n, 0.003, 0.08, 0.7, 0.03)


def arp(freq, n, duty=0.125):
    """Arpej notası: dar pulse (0.125), parlak ve ince; NES'in imza sesi."""
    return pulse(freq, n, duty) * adsr(n, 0.002, 0.05, 0.35, 0.02)


# ---------------------------------------------------------------- ARRANGEMENT
@dataclass
class Bar:
    """Bir ölçü. level: full/thin/break/build. chord: None ise ilerlemeden sırayla gelir.
    play: sadece bu enstrümanlar çalsın (None = seviyenin varsayılanı).
    mute: bu enstrümanları sustur. patterns: seviye desenlerinin üstüne yazılacak desenler."""
    level: str = "full"
    chord: str = None
    play: tuple = None
    mute: tuple = ()
    patterns: dict = field(default_factory=dict)


class Song:
    def __init__(self, bars, bpm=120, bass_wave="pulse", arp_duty=0.125, gains=None, fps=FPS):
        self.bars = [b if isinstance(b, Bar) else Bar(b) for b in bars]
        self.bpm = bpm
        self.fps = fps  # sadece bar_frame/frames için: ses örnek cinsinden hesaplanır
        self.bass_wave = bass_wave
        self.arp_duty = arp_duty
        self.gains = {**GAINS, **(gains or {})}
        self._cache = {}

    # ------------------------------------------------ zaman
    def step_sample(self, step):
        """Şarkının başından itibaren 'step'inci adımın örneği (tam sayı, kayma yok)."""
        return step * SR * 60 // (self.bpm * 4)

    def bar_sample(self, i):
        return self.step_sample(i * STEPS)

    def bar_frame(self, i):
        """i. ölçünün başladığı video karesi (120 BPM, 30 fps'de tam olarak i * 60)."""
        return self.bar_sample(i) // spf(self.fps)

    @property
    def length(self):
        """Toplam uzunluk (örnek)."""
        return self.bar_sample(len(self.bars))

    @property
    def frames(self):
        return self.length // spf(self.fps)

    # ------------------------------------------------ notalar
    def chord_of(self, i):
        return self.bars[i].chord or PROGRESSION[i % len(PROGRESSION)]

    def _hit(self, name, *args):
        """Aynı ses tekrar tekrar sentezlenmesin: (isim, argümanlar) anahtarıyla sakla."""
        key = (name,) + args
        if key not in self._cache:
            self._cache[key] = {"kick": kick, "snare": snare, "hihat": hihat,
                                "tick": sfx.tick, "bass": self._bass, "arp": self._arp}[name](*args)
        return self._cache[key]

    def _bass(self, midi, n):
        return bass(midi_to_hz(midi), n, self.bass_wave)

    def _arp(self, midi, n):
        return arp(midi_to_hz(midi), n, self.arp_duty)

    def events(self):
        """Şarkıdaki her vuruş: (örnek, enstrüman, ölçü, adım, nota).
        Hem ses render'ı hem görüntü (ör. kick'te ekran titresin) bu listeyi kullanır."""
        ev = []
        build_idx = 0
        for i, bar in enumerate(self.bars):
            root, ivals = CHORDS[self.chord_of(i)]
            pats = {**PATTERNS[bar.level], **bar.patterns}
            names = [k for k in pats if (bar.play is None or k in bar.play) and k not in bar.mute]
            base = i * STEPS
            for name in names:
                pat = pats[name]
                if pat is None:  # build hihat: 4 * 2^sıra vuruş, ölçüye eşit dağılmış
                    dens = 4 * 2 ** build_idx
                    a, b = self.bar_sample(i), self.bar_sample(i + 1)
                    ev += [(a + (b - a) * k // dens, name, i, None, None) for k in range(dens)]
                    continue
                for s, c in enumerate(pat):
                    if c != "x":
                        continue
                    pos = self.step_sample(base + s)
                    m = None
                    if name == "bass":
                        m = root
                    elif name == "arp":
                        arp_root = 57 + (root - 9) % 12  # arpej A3..G#4 aralığında
                        m = arp_root + ivals[ARP_ORDER[s]]
                    ev.append((pos, name, i, s, m))
            if bar.level == "build":
                build_idx += 1
        ev.sort(key=lambda e: (e[0], e[1]))
        return ev

    # ------------------------------------------------ render
    def render(self, loop=False):
        """Şarkıyı mono diziye çizer. Uzunluk = ölçü sayısı * ölçü uzunluğu.

        loop=True: son ölçüde başlayıp şarkı bitince hâlâ çınlayan notaların kuyruğu
        kesilmez, şarkının BAŞINA eklenir. Böylece dosya başa sarınca sanki son ölçüden
        ilk ölçüye kesintisiz geçilmiş gibi duyulur (ilerleme A -> Dm diye çözülür)."""
        total = self.length
        tail = samples(1.0)
        out = np.zeros(total + tail)
        ev = self.events()
        # bas notası bir sonraki bas notasına kadar sürer (legato)
        bass_pos = [e[0] for e in ev if e[1] == "bass"] + [total]
        step_len = self.step_sample(1)
        for pos, name, bar_i, step, m in ev:
            if name == "bass":
                nxt = bass_pos[bass_pos.index(pos) + 1]
                snd = self._hit("bass", m, min(nxt - pos, step_len * 4))
            elif name == "arp":
                snd = self._hit("arp", m, step_len)
            else:
                snd = self._hit(name)
            out[pos:pos + len(snd)] += snd * self.gains[name]

        # break ölçüleri: önce kekeleme, sonra son vuruşu sustur
        for i, bar in enumerate(self.bars):
            if bar.level != "break":
                continue
            a, b = self.bar_sample(i), self.bar_sample(i + 1)
            eighth = (b - a) // 8
            out = fx.stutter(out, a, eighth, 4)             # ilk 8'liği 4 kez: ka-ka-ka-ka
            out = fx.drop_beat(out, a + (b - a) * 3 // 4, (b - a) // 4)  # 4. vuruş sessiz

        if loop:
            out[:tail] += out[total:total + tail]
            return out[:total]
        return fade(out[:total], 0, 0.005)  # döngü yoksa kesilen kuyrukta tık olmasın
