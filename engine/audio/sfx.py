"""sfx: hazır ses efektleri. Her fonksiyon mono bir numpy dizisi döndürür.

Hepsi aynı tepe seviyesine (PEAK) ayarlanır; farklı efektlerin birbirine göre
yüksekliği timeline'daki 'gain' ile belirlenir, burada değil.
Gürültü içeren efektler seed alır: aynı seed -> aynı ses.

Telefon hoparlörü notu: Çoğu efekt 300 Hz üstünde yaşar. Bas gerektiren efektlere
(land, buffer_swap) drive() ile harmonik eklenir ki küçük hoparlörde de 'güm' duyulsun.
"""
import numpy as np
from .synth import (SR, samples, pulse, sine, noise, adsr, decay, sweep,
                    bitcrush, downsample, lowpass, highpass, drive, fade, midi_to_hz)
from . import fx

PEAK = 0.7


def _norm(x, peak=PEAK):
    """Tepe noktasını 'peak'e getirir ve uçlara mikro fade koyar."""
    m = np.max(np.abs(x))
    return fade(x * (peak / m) if m > 0 else x, 0.0005, 0.002)


def tick(seed=1):
    """Saat tıkı: 2 ms'lik tiz gürültü patlaması + 3 kHz'lik kısacık ton.
    Tıklar dizisinin (click_train) yapı taşı. Kısa olması önemli: saniyede 60 tık
    çalınca bile birbirine karışmasın."""
    n = samples(0.006)
    click = highpass(noise(n, seed), 2000) * decay(n, 0.0012)
    tone = pulse(3000, n, 0.5) * decay(n, 0.0015) * 0.5
    return _norm(click + tone)


def key_click(seed=2):
    """Klavye tuşu: önce plastik 'tık' (gürültü), hemen ardından tuşun dibe vurması
    (alçak, kısa ton). Seed değiştirince her tuş biraz farklı çıkar."""
    n = samples(0.035)
    top = highpass(noise(n, seed), 1500) * decay(n, 0.003)
    rng = np.random.default_rng(seed)
    bottom_f = 1100 + rng.integers(0, 300)  # her tuşun tınısı biraz farklı
    bottom = pulse(bottom_f, n, 0.25) * decay(n, 0.006) * 0.4
    bottom = np.roll(bottom, samples(0.004))
    bottom[:samples(0.004)] = 0
    return _norm(bitcrush(top + bottom, 6))


def blip(pitch=880.0):
    """Menü 'blip'i: 60 ms'lik dar pulse, hızlı sönüm."""
    n = samples(0.06)
    return _norm(pulse(pitch, n, 0.25) * adsr(n, 0.001, 0.02, 0.4, 0.03))


def jump():
    """Zıplama: 220 Hz'den 880 Hz'e yukarı süpürme. Klasik platform oyunu sesi;
    perde yükselişi 'yukarı hareket' gibi algılanır."""
    n = samples(0.16)
    f = sweep(220, 880, n)
    return _norm(pulse(f, n, 0.25) * adsr(n, 0.002, 0.05, 0.6, 0.06))


def land():
    """Yere iniş: boğuk gürültü + 90'dan 40 Hz'e düşen sinüs. drive() harmonik
    ekler; telefonda 40 Hz duyulmaz ama onun 2., 3. katları duyulur."""
    n = samples(0.13)
    thud = drive(sine(sweep(90, 40, n), n), 3.0) * decay(n, 0.04)
    dust = lowpass(noise(n, 11), 1200) * decay(n, 0.02) * 1.5
    return _norm(thud + dust)


def wing_flap(seed=3):
    """Yarasa kanadı: bant geçiren gürültü 'fışş'ı. Ses önce açılıp sonra kapanır
    (kanadın inişi), tek bir hava itmesi gibi."""
    n = samples(0.09)
    air = highpass(lowpass(noise(n, seed), 2500), 400)
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    return _norm(air * env)


def hitbox_beep():
    """Çarpışma kutusu uyarısı: iki kısa kare dalga bip (1760 Hz), arada boşluk.
    Hata ayıklama ekranındaki 'bip bip' hissi."""
    n = samples(0.05)
    b = pulse(1760, n, 0.5) * adsr(n, 0.001, 0.005, 0.8, 0.005)
    gap = np.zeros(samples(0.04))
    return _norm(np.concatenate([b, gap, b]))


def layer_note(pitch=69):
    """Katman notası: her yeni katman çizildiğinde çalınacak kısa pluck.
    pitch: MIDI nota numarası (ör. 62 = D4) ya da Hz (100'den büyükse Hz sayılır).
    Katmanlar yükseldikçe perdeyi yükseltirsen 'inşa ediliyor' hissi verir."""
    f = pitch if pitch > 127 else midi_to_hz(pitch)
    n = samples(0.18)
    tone = pulse(f, n, 0.125) * 0.7 + pulse(f * 2, n, 0.5) * 0.15
    return _norm(tone * adsr(n, 0.002, 0.08, 0.25, 0.08))


def buffer_swap():
    """Tampon değişimi: yüksekten alçağa süpüren gürültü 'vuuş' + sonunda bas vuruşu.
    Ekranın bir anda yenilendiği an."""
    n_sw = samples(0.28)
    sw = noise(n_sw, 21)
    # süpürme: kesim frekansı zamanla düşsün diye sinyali 4 parçaya bölüp her parçayı
    # farklı frekansla filtreliyoruz (basit ama işe yarar)
    parts = np.array_split(sw, 4)
    cut = [6000, 3500, 1800, 900]
    sw = np.concatenate([lowpass(pp, c) for pp, c in zip(parts, cut)])
    sw *= np.linspace(0.2, 1.0, n_sw) ** 2
    n_k = samples(0.25)
    kick = drive(sine(sweep(140, 45, n_k), n_k), 2.5) * decay(n_k, 0.07)
    return _norm(np.concatenate([sw * 0.6, kick]))


def tape_stop(seed=4):
    """Bant durması efekti: kısa bir D minör arpej çalar ve yavaşlayarak durur."""
    notes = [62, 65, 69, 74, 69, 65, 62, 65]
    step = samples(0.07)
    seq = np.concatenate([pulse(midi_to_hz(m), step, 0.25) * adsr(step, 0.001, 0.03, 0.5, 0.02)
                          for m in notes])
    seq = np.concatenate([seq, seq])
    return _norm(fx.tape_stop(seq, samples(0.25), dur=0.75))


def glitch(seed=5):
    """Glitch: rastgele uzunlukta kesik parçalar; her parça ya bozuk gürültü ya da
    rastgele perdede pulse. Seed hangi parçanın ne olacağını belirler."""
    rng = np.random.default_rng(seed)
    out = []
    total = 0
    while total < samples(0.32):
        n = int(rng.integers(samples(0.008), samples(0.04)))
        if rng.random() < 0.5:
            seg = downsample(noise(n, int(rng.integers(1 << 30))), int(rng.integers(2, 12)))
        else:
            seg = pulse(float(rng.choice([110, 220, 440, 880, 1760])), n,
                        float(rng.choice([0.125, 0.25, 0.5])))
        if rng.random() < 0.25:
            seg = np.zeros(n)  # ara ara kopukluk
        out.append(bitcrush(seg, int(rng.integers(3, 6))))
        total += n
    return _norm(np.concatenate(out))


def x2_riser():
    """X2 yükselişi: 1 saniyede bir oktav yukarı çıkan pulse + hızlanan titreşim
    (tremolo) + açılan gürültü. Sonunda 'iki katı hız' hissi."""
    n = samples(1.0)
    k = np.linspace(0, 1, n)
    f = sweep(220, 440, n)
    trem_rate = 4 + 28 * k ** 2                       # tremolo 4 Hz'den 32 Hz'e
    trem = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * np.cumsum(trem_rate) / SR))
    tone = (pulse(f, n, 0.25) + 0.5 * pulse(f * 2.0, n, 0.125)) * trem
    hiss = highpass(noise(n, 31), 3000) * k ** 3
    return _norm((tone * 0.7 + hiss * 0.5) * k ** 0.7)



def chime():
    """Yumuşak açılış çanı: buffer_swap'ın 'vuuş'unun kısık, alçak geçirilmiş hali ve
    ardından Dm arpeji (D5, A5, D6) zil gibi sönen sinüslerle. Kick yok, bu yüzden
    buffer_swap'tan daha yumuşak. Bir pencere ya da kapanış kartı açılırken kullanılır."""
    n_sw = samples(0.18)
    sw = lowpass(noise(n_sw, 23), 1400) * np.linspace(0, 1, n_sw) ** 2 * 0.35
    n = samples(0.9)
    bell = np.zeros(n)
    for i, m in enumerate((74, 81, 86)):
        d = samples(0.07) * i
        k = n - d
        f = midi_to_hz(m)
        # sinüs + 2,76 kat kısmi (çan rengi), hızlı sönen kısmi + yavaş sönen gövde
        tone = sine(f, k) * decay(k, 0.35) + 0.25 * sine(f * 2.76, k) * decay(k, 0.08)
        bell[d:] += tone * adsr(k, 0.004, 0.05, 1.0, 0.05) * (1.0 - 0.15 * i)
    return _norm(np.concatenate([sw, bell]))


# Ada göre erişim: cue sistemi 'jump' yazınca jump()'ı bulabilsin.
REGISTRY = {
    "tick": tick, "key_click": key_click, "blip": blip, "jump": jump, "land": land,
    "wing_flap": wing_flap, "hitbox_beep": hitbox_beep, "layer_note": layer_note,
    "buffer_swap": buffer_swap, "tape_stop": tape_stop, "glitch": glitch,
    "x2_riser": x2_riser, "chime": chime,
}
