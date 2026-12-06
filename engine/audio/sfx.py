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


# ---------------------------------------------------------------- YARIŞ (video 003)
def engine_loop(pitch=1.0, seconds=2.0, base=55.0, seed=41):
    """Motor sesi. pitch: sabit çarpan, (başlangıç, bitiş) ya da örnek başına dizi;
    1.0 = rölanti (55 Hz ateşleme), 2.0 = bir oktav tiz (gaz). Ateşleme darbeleri: dar
    pulse + yarım frekansta kalın pulse + her darbede açılan gürültü (silindir patlaması).
    drive() ile harmonik eklenir: telefonda 55 Hz değil, onun katları duyulur."""
    n = samples(seconds)
    if isinstance(pitch, tuple):
        k = sweep(pitch[0], pitch[1], n)
    else:
        k = np.broadcast_to(np.asarray(pitch, dtype=np.float64), (n,)).copy()
    f = base * k
    body = pulse(f, n, 0.18) * 0.6 + pulse(f / 2, n, 0.5) * 0.35
    ph = np.cumsum(f) / SR % 1.0                                # her ateşlemede gürültü patlar
    burst = lowpass(noise(n, seed), 2500) * np.exp(-ph * 6) * 0.5
    return _norm(fade(drive(lowpass(body + burst, 2200), 2.2), 0.02, 0.03))


def whoosh_pass(seed=42):
    """Yanından geçme: gürültü yaklaşırken açılır ve tizleşir, geçince kısılır ve
    boğuklaşır; içinde düşen bir ton (Doppler: yaklaşan tiz, uzaklaşan pes)."""
    n = samples(0.7)
    env = np.exp(-((np.linspace(-1, 1, n)) / 0.35) ** 2)
    parts = np.array_split(noise(n, seed), 6)
    cuts = [1500, 3000, 5500, 5500, 2500, 1000]
    air = np.concatenate([lowpass(pp, c) for pp, c in zip(parts, cuts)])
    tone = pulse(sweep(520, 300, n), n, 0.25) * 0.35
    return _norm((air + tone) * env)


def whistle():
    """Çizgi film ıslığı: hızla yükselen sinüs + titreme (vibrato); 'vıjjt' diye uçma."""
    n = samples(0.45)
    k = np.linspace(0, 1, n)
    f = sweep(900, 2600, n) * (1 + 0.03 * np.sin(2 * np.pi * 22 * k * 0.45))
    return _norm(sine(f, n) * adsr(n, 0.01, 0.05, 0.8, 0.12))


def stretch_creak(seconds=0.9, seed=43):
    """Lastik gerilme gıcırtısı: yapış-kay (stick-slip) tıkları giderek sıklaşır,
    altında yavaşça yükselen ince bir pulse. Gerildikçe ses yükselir."""
    n = samples(seconds)
    k = np.linspace(0, 1, n)
    rate = 14 + 50 * k ** 1.5
    ph = np.cumsum(rate) / SR % 1.0
    clicks = highpass(noise(n, seed), 900) * (ph < 0.12) * 0.8
    tone = pulse(sweep(170, 340, n), n, 0.125) * 0.25 * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * k * seconds))
    return _norm((clicks + tone) * (0.3 + 0.7 * k))


def boing():
    """Yay sesi: perdesi hızla sallanan ve sönen bir ton (gevşeyen lastik)."""
    n = samples(0.55)
    t = np.arange(n) / SR
    f = 260 + 140 * np.sin(2 * np.pi * 11 * t) * np.exp(-t / 0.18) + 60 * t
    return _norm((pulse(f, n, 0.25) * 0.7 + sine(f / 2, n) * 0.4) * decay(n, 0.2))


def stamp():
    """Mühür: tok gövde vuruşu (land'den kısa ve alçak) + kâğıda çarpan şaplak gürültü."""
    n = samples(0.22)
    thud = drive(sine(sweep(120, 45, n), n), 3.0) * decay(n, 0.05)
    slap = highpass(noise(n, 44), 1200) * decay(n, 0.012) * 1.2
    return _norm(thud + slap)


def chest_open(seed=45):
    """Sandık açılışı: menteşe gıcırtısı (titreyen alçak pulse) + D minör parıltı arpeji."""
    n1 = samples(0.28)
    k = np.linspace(0, 1, n1)
    creak = pulse(sweep(140, 210, n1) * (1 + 0.06 * np.sin(2 * np.pi * 37 * k)), n1, 0.125)
    creak = lowpass(creak, 1800) * np.sin(np.pi * k) * 0.6
    n2 = samples(0.6)
    sparkle = np.zeros(n2)
    for i, m in enumerate((74, 77, 81, 86)):
        d = samples(0.06) * i
        kk = n2 - d
        sparkle[d:] += pulse(midi_to_hz(m), kk, 0.125) * decay(kk, 0.12) * 0.5
    return _norm(np.concatenate([creak, sparkle]))


def eraser(seconds=0.6, seed=46):
    """Silgi: kâğıda sürtünme. Bant geçiren gürültü, saniyede ~11 kez ileri-geri
    sürtme zarfıyla açılıp kapanır."""
    n = samples(seconds)
    t = np.arange(n) / SR
    rub = highpass(lowpass(noise(n, seed), 3200), 500)
    env = (0.5 + 0.5 * np.sin(2 * np.pi * 11 * t)) ** 2
    return _norm(rub * env * adsr(n, 0.02, 0.05, 1.0, 0.08))


def rubber_twang():
    """Lastik bandın 'twang'ı: titreşerek (vibrato hızlı, derin, sönen) aşağı kayan
    pulse + derin bas vuruşu + üstte parıltı (D minör, tiz)."""
    n = samples(1.3)
    t = np.arange(n) / SR
    vib = 1 + 0.09 * np.sin(2 * np.pi * 17 * t) * np.exp(-t / 0.5)
    f = sweep(520, 120, n) * vib
    tw = (pulse(f, n, 0.25) * 0.6 + pulse(f * 0.5, n, 0.5) * 0.3) * decay(n, 0.45)
    nk = samples(0.4)
    kick = np.zeros(n)
    kick[:nk] = drive(sine(sweep(110, 38, nk), nk), 3.0) * decay(nk, 0.12)
    sp = np.zeros(n)
    for i, m in enumerate((86, 89, 93, 98)):
        d = samples(0.05) * i + samples(0.04)
        kk = n - d
        sp[d:] += sine(midi_to_hz(m), kk) * decay(kk, 0.15) * 0.25
    return _norm(tw + kick * 0.9 + sp)


def rubber_twang_reverse():
    """Ters twang: aynı sesin tersten çalınışı (yükselen, emilen); silinme anı için."""
    x = rubber_twang()[::-1].copy()
    return _norm(fade(x, 0.05, 0.005))


# ---------------------------------------------------------------- VURUŞ (video 004)
_HIT = {   # ağırlık: (süre sn, bas başlangıç/bitiş Hz, bas sönümü, çatırtı sönümü, drive)
    "light":  (0.16, (190, 70), 0.035, 0.010, 2.0),
    "medium": (0.26, (150, 50), 0.060, 0.018, 2.6),
    "heavy":  (0.42, (120, 38), 0.110, 0.030, 3.4),
}


def hit_impact(weight="medium", seed=61, material="metal"):
    """Vuruş sesi: bas + çatırtı. Bas, hızla düşen sinüsün drive() ile kalınlaştırılmış
    hali (telefonda harmonikleri duyulur); çatırtı, bitcrush'lı tiz gürültü patlaması
    (kılıcın 'çat'ı). weight ağırlaştıkça bas daha pes, daha uzun ve daha kirli olur.
    material="flesh": ete vuruş (tok bas 'güm' + boğuk et sesi, metal tıngırtısı yok)."""
    if material == "flesh":
        return _hit_flesh(weight, seed)
    dur, (f0, f1), bd, cd, dr = _HIT[weight]
    n = samples(dur)
    body = drive(sine(sweep(f0, f1, n), n) * decay(n, bd), dr)
    crack = bitcrush(highpass(noise(n, seed), 1800) * decay(n, cd), 4) * 0.9
    sub = pulse(f1 * 2, n, 0.5) * decay(n, bd * 0.7) * 0.25        # küçük hoparlör için kare dalga katı
    return _norm(body + crack + sub)


def _hit_flesh(weight, seed):
    """Ete vuruş: daha pes ve daha uzun sönen, az kirli bir 'güm' (bas) + alçak geçiren
    filtreden geçmiş gürültü 'tok'u (boğuk et sesi, 500 Hz altı) + kısa, yumuşak bir
    şaplak (200-1200 Hz bandı, 12 ms). Tiz çatırtı ve bitcrush yok; karışım iki kez 1800 Hz
    alçak geçirenden geçer: metal tıngırtısı olmaz."""
    dur, (f0, f1), bd, cd, dr = _HIT[weight]
    n = samples(dur * 1.15)
    body = drive(sine(sweep(f0 * 0.75, f1 * 0.8, n), n) * decay(n, bd * 1.25), dr * 0.7)
    thud = lowpass(noise(n, seed), 500) * decay(n, cd * 3.0) * 1.3
    slap = lowpass(highpass(noise(n, seed + 1), 200), 1200) * decay(n, 0.012) * 0.5
    sub = pulse(f1 * 1.6, n, 0.5) * decay(n, bd * 0.6) * 0.2
    mix = lowpass(lowpass(body + thud + slap + sub, 1800), 1800)   # boğuk: iki kat alçak geçiren
    return _norm(fade(mix, 0.001, 0.02))


def hit_rattle(seconds=0.8, rate=24.0, seed=62):
    """Sönerek azalan titreşim: 'rate' Hz'de açılıp kapanan boğuk vızıltı (titreyen
    düşman), genliği ve titreme hızı zamanla düşer: önce sert, sonra hafif."""
    n = samples(seconds)
    t = np.arange(n) / SR
    env = np.exp(-t / (seconds * 0.35))
    ph = np.cumsum(rate * (1 - 0.5 * t / seconds)) / SR
    gate = (np.sin(2 * np.pi * ph) > 0).astype(float)
    buzz = pulse(95, n, 0.25) * 0.6 + lowpass(noise(n, seed), 1600) * 0.5
    return _norm(fade(buzz * gate * env, 0.002, 0.02))


# Ada göre erişim: cue sistemi 'jump' yazınca jump()'ı bulabilsin.
REGISTRY = {
    "tick": tick, "key_click": key_click, "blip": blip, "jump": jump, "land": land,
    "wing_flap": wing_flap, "hitbox_beep": hitbox_beep, "layer_note": layer_note,
    "buffer_swap": buffer_swap, "tape_stop": tape_stop, "glitch": glitch,
    "x2_riser": x2_riser, "chime": chime,
    "engine_loop": engine_loop, "whoosh_pass": whoosh_pass, "whistle": whistle,
    "stretch_creak": stretch_creak, "boing": boing, "stamp": stamp, "chest_open": chest_open,
    "eraser": eraser, "rubber_twang": rubber_twang, "rubber_twang_reverse": rubber_twang_reverse,
    "hit_impact": hit_impact, "hit_rattle": hit_rattle,
    "hit_impact_flesh": lambda weight="medium", seed=61: hit_impact(weight, seed, "flesh"),
}
