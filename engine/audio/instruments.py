"""instruments: "durmalı" metal riff için yeniden kullanılabilir enstrümanlar (video 004'ten).

Hepsi mono numpy dizisi döndürür; tepe ~1'e normalize. Sadece numpy + synth.

    chug(freq, n)              palm-mute riff notası: kare dalga + oktav altı bas, kısa sönüm
    choir_pad(freqs, n)        koro pedi: detune testere, yumuşak filtre, yavaş açılış
    bell(freq, n)              çan: vurgu ve son akor için (uyumsuz kısmi tonlar)
    lead(freq, n)              lead melodi: dar pulse + hafif vibrato
    impact(weight)             darbe: bas "güm" + kısa gürültü; ağırda alt oktav
    tremolo(x, start, ...)     sönerek azalan titreşim (genlik kapısı), bir aralığa
"""
import numpy as np
from .synth import (SR, samples, pulse, sine, noise, decay, sweep, lowpass, highpass, drive,
                    fade, phase)


def _norm(x, peak=1.0):
    m = np.max(np.abs(x))
    return x * (peak / m) if m > 0 else x


def saw(freq, n, phase0=0.0):
    """Testere dalga: bütün harmonikler (1/n), parlak ve dolgun. Koro pedinin hammaddesi."""
    return 2.0 * phase(freq, n, phase0) - 1.0


# ---------------------------------------------------------------- RİFF
def chug(freq, n, mute=0.045, cutoff=1600):
    """Palm-mute benzeri riff notası. Gitaristin avucu teli köprüde bastırır: ses kalın,
    boğuk ve çok kısa olur. Burada: kare dalga (temel) + bir oktav altı kare dalga (bas
    gövdesi) + az bir oktav üstü dar pulse (telefonda duyulan harmonikler), drive ile
    kirletilir, alçak geçirenle boğulur, çok kısa üstel sönümle kesilir."""
    x = pulse(freq, n, 0.5) * 0.6 + pulse(freq / 2, n, 0.5) * 0.4 + pulse(freq * 2, n, 0.25) * 0.35
    x = lowpass(drive(x, 2.2), cutoff)
    env = decay(n, mute) * np.minimum(1.0, np.arange(n) / samples(0.002))
    return _norm(fade(x * env, 0, 0.004))


# ---------------------------------------------------------------- PED VE MELODİ
def choir_pad(freqs, n, attack=0.35, release=0.25, detune=0.006, cutoff=1400):
    """Koro pedi: her nota için 3 testere, birbirinden hafif (± detune) kaymış; kayma
    sesleri yavaşça dalgalandırır (chorus), tek osilatörün sertliği gider. Yumuşak alçak
    geçiren tizleri alır, yavaş açılış "aaah" girişini verir."""
    x = np.zeros(n)
    for i, f in enumerate(freqs):
        for j, d in enumerate((-detune, 0.0, detune)):
            x += saw(f * (1 + d), n, phase0=(i * 0.31 + j * 0.17) % 1.0)
    x = lowpass(lowpass(x, cutoff), cutoff * 1.5)
    na, nr = min(n, samples(attack)), min(n, samples(release))
    env = np.ones(n)
    env[:na] = np.linspace(0, 1, na) ** 1.5
    env[n - nr:] *= np.linspace(1, 0, nr)
    return _norm(x * env)


def bell(freq, n, time=0.9):
    """Çan: temel + uyumsuz kısmi tonlar (2.76x, 5.4x, 8.93x; gerçek çanlardaki gibi tam
    kat değil). Tiz kısmiler hızlı, temel yavaş söner: "dıııng". Vurgu ve son akor için."""
    x = np.zeros(n)
    for ratio, amp, t in ((1.0, 1.0, time), (2.0, 0.5, time * 0.6), (2.76, 0.45, time * 0.35),
                          (5.4, 0.25, time * 0.18), (8.93, 0.12, time * 0.1)):
        x += sine(freq * ratio, n) * amp * decay(n, t)
    att = np.minimum(1.0, np.arange(n) / samples(0.001))
    return _norm(fade(x * att, 0, 0.01))


def lead(freq, n, vibrato=5.5, depth=0.006):
    """Lead melodi: dar pulse (0.25, nazal ve parlak) + aynı notada testere (dolgu);
    nota açıldıktan 0,15 sn sonra başlayan hafif vibrato şarkı söyler gibi yapar."""
    t = np.arange(n) / SR
    vib = 1 + depth * np.sin(2 * np.pi * vibrato * t) * np.clip((t - 0.15) / 0.2, 0, 1)
    f = freq * vib
    x = pulse(f, n, 0.25) * 0.7 + saw(f, n) * 0.35
    x = lowpass(x, 3200)
    na, nr = min(n, samples(0.008)), min(n, samples(0.06))
    env = np.full(n, 0.85)
    env[:na] = np.linspace(0, 1, na)
    env[n - nr:] *= np.linspace(1, 0, nr)
    return _norm(x * env)


# ---------------------------------------------------------------- DARBE
_IMPACT = {          # (süre sn, gövde f0 -> f1 Hz, gövde sönümü, gürültü sönümü, alt oktav)
    "light":  (0.30, (110, 48), 0.07, 0.012, False),
    "medium": (0.45, (95, 42), 0.11, 0.018, False),
    "heavy":  (0.70, (85, 36), 0.18, 0.025, True),
    "giant":  (1.20, (80, 30), 0.30, 0.035, True),
}


def impact(weight="medium", seed=71):
    """Darbe: bas "güm" (hızla pesleşen sinüs, drive ile kalınlaşmış) + kısa gürültü
    patlaması (250-2500 Hz: darbenin ilk anı, telefon hoparlörü bunu çalar) + gövdenin
    iki oktav üstünde kısa bir "tok" (küçük hoparlörde güm'ün yerini tutar).
    Ağır ve dev vuruşta bir oktav altı gövde eklenir (yer sarsılır)."""
    dur, (f0, f1), bd, nd, sub = _IMPACT[weight]
    n = samples(dur)
    body = drive(sine(sweep(f0, f1, n), n) * decay(n, bd), 2.4)
    burst = lowpass(highpass(noise(n, seed), 250), 2500) * decay(n, nd) * 1.6   # telefonda duyulan "tak"
    knock = sine(sweep(f0 * 4, f0 * 2, n), n) * decay(n, nd * 1.5) * 0.5            # gövdenin üst katı
    x = body + burst + knock
    if sub:
        x += sine(sweep(f0 / 2, f1 / 2, n), n) * decay(n, bd * 1.4) * 0.7
    return _norm(fade(x, 0.0005, 0.03))


# ---------------------------------------------------------------- EFEKT
def tremolo(x, start, length, rate=(14.0, 5.0), depth=(1.0, 0.2)):
    """x[start : start+length] aralığında sönerek azalan titreşim: genlik 'rate' Hz'de
    açılıp kapanır; hız ve derinlik baştan sona azalır (önce sert, sonra hafif). Aynı
    uzunlukta yeni dizi döndürür."""
    y = x.copy()
    a, b = max(0, start), min(len(y), start + length)
    m = b - a
    if m <= 0:
        return y
    k = np.linspace(0, 1, m)
    r = rate[0] + (rate[1] - rate[0]) * k
    d = depth[0] + (depth[1] - depth[0]) * k
    ph = np.cumsum(r) / SR
    gate = 0.5 + 0.5 * np.cos(2 * np.pi * ph)            # 1 -> 0 -> 1, yumuşak
    y[a:b] *= 1 - d * (1 - gate)
    return y
