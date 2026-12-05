"""synth: sesin en küçük yapı taşları (osilatörler, zarf, filtre, bozucular).

TEMEL FİKİR: Dijital ses, saniyede SR kez ölçülmüş bir dalganın sayı listesidir.
Burada SR = 48000: her saniye 48000 sayı. Her sayı -1 ile +1 arasında; hoparlör zarı
o anda ne kadar ileride/geride duracak, onu söyler.

Video 30 fps. 48000 / 30 = 1600: her video karesine TAM 1600 örnek düşer. Kesirli sayı
olmadığı için "kare 45'te zıpla" demek "örnek 72000'de zıpla" demektir; ses ve görüntü
asla kaymaz (sample-accurate senkron).

Bu dosyadaki her fonksiyon numpy dizisi (float64, mono) döndürür. Gürültü kullanan
her şey seed alır: aynı seed -> aynı sayılar -> byte byte aynı WAV.
"""
import numpy as np

SR = 48000                 # örnekleme hızı (sample rate): saniyedeki örnek sayısı
FPS = 30                   # videonun kare hızı
SPF = SR // FPS            # kare başına örnek (samples per frame) = 1600
assert SR % FPS == 0, "SR, FPS'e tam bölünmeli; yoksa kareler ile örnekler kayar"

CEILING = 10 ** (-1 / 20)  # -1 dBFS = 0.891: sesin çıkabileceği en yüksek nokta


# ---------------------------------------------------------------- ZAMAN ÇEVİRİLERİ
def samples(seconds):
    """Saniyeyi örnek sayısına çevirir (en yakın tam sayı)."""
    return int(round(seconds * SR))


def spf(fps=FPS):
    """Kare başına örnek. 30 fps -> 1600, 60 fps -> 800. SR'ye tam bölünmeyen fps reddedilir:
    kesirli olsaydı ses ve görüntü her karede biraz kayardı."""
    if SR % fps:
        raise ValueError(f"{SR} örnek/sn, {fps} fps'e tam bölünmüyor")
    return SR // fps


def frame_to_sample(frame, fps=FPS):
    """Kare numarası -> o karenin ilk örneği. Tam sayı çarpımı, yuvarlama yok."""
    return int(frame) * spf(fps)


def midi_to_hz(note):
    """MIDI nota numarası -> frekans. 69 = A4 = 440 Hz, her +12 bir oktav (frekans x2)."""
    return 440.0 * 2.0 ** ((note - 69) / 12.0)


_NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def note(name):
    """'D2', 'C#4', 'Bb3' gibi isimleri MIDI numarasına çevirir."""
    base = _NAMES[name[0].upper()]
    rest = name[1:]
    if rest[:1] in ("#", "b"):
        base += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    return base + 12 * (int(rest) + 1)


# ---------------------------------------------------------------- FAZ
def phase(freq, n, phase0=0.0):
    """Osilatörün fazı (devir cinsinden, 0..1 arası tekrar eder).

    freq tek sayı ya da n uzunlukta dizi olabilir (pitch sweep için).
    Her örnekte faz freq/SR kadar ilerler; cumsum bu küçük adımları toplar.
    FAZ SÜREKLİLİĞİ: frekans değişse bile faz kaldığı yerden devam eder, dalga
    aniden zıplamaz. Zıplasaydı hoparlörde "çıt" diye duyulurdu.
    """
    f = np.broadcast_to(np.asarray(freq, dtype=np.float64), (n,))
    ph = phase0 + np.concatenate(([0.0], np.cumsum(f[:-1]) / SR))
    return ph % 1.0


# ---------------------------------------------------------------- OSİLATÖRLER
def pulse(freq, n, duty=0.5, phase0=0.0):
    """Kare/pulse dalga: devrin 'duty' kadarında +1, kalanında -1.

    duty 0.5 = klasik kare dalga, sadece tek harmonikler (1, 3, 5...): oyuk, kalın ses.
    duty 0.25 ve 0.125 = dar pulse, neredeyse BÜTÜN harmonikler var: ince, nazal, parlak.
    Harmonik = temel frekansın tam katları. 60 Hz'lik bir notanın harmonikleri 120, 180,
    240... Hz. Telefon hoparlörü ~300 Hz altını neredeyse hiç çalamaz, ama beyin
    harmoniklerin aralığından temel notayı "duyar" (kayıp temel / missing fundamental).
    Bu yüzden basta dar pulse kullanmak, telefonda da bas hissi verir.
    Ortalamayı (DC) çıkarıyoruz: dar pulse'ta dalga çoğu zaman -1'de durur, bu da
    hoparlörü boşuna bir tarafa iter ve tepe payını yer.
    """
    wave = np.where(phase(freq, n, phase0) < duty, 1.0, -1.0)
    return wave - (2 * duty - 1)


def triangle(freq, n, phase0=0.0):
    """Üçgen dalga: yumuşak, flüt gibi. Harmonikleri çok hızlı zayıflar (1/n²);
    bu yüzden 60 Hz'lik üçgen bas telefonda neredeyse duyulmaz."""
    return 4.0 * np.abs(phase(freq, n, phase0) - 0.5) - 1.0


def sine(freq, n, phase0=0.0):
    """Sinüs: tek frekans, hiç harmonik yok. Kick davulunun gövdesi için."""
    return np.sin(2 * np.pi * phase(freq, n, phase0))


def noise(n, seed, rate=None):
    """Beyaz gürültü (seed'li). rate verilirse her 1/rate saniyede bir yeni değer
    seçilir ve o değer tutulur (sample-and-hold): düşük rate = boğuk, eski konsol hışırtısı."""
    rng = np.random.default_rng(seed)
    if rate is None:
        return rng.random(n) * 2.0 - 1.0
    hold = max(1, int(round(SR / rate)))
    vals = rng.random(n // hold + 1) * 2.0 - 1.0
    return np.repeat(vals, hold)[:n]


# ---------------------------------------------------------------- ZARF VE SÜPÜRME
def adsr(n, a=0.005, d=0.05, s=0.6, r=0.05):
    """ADSR zarfı: bir notanın ses yüksekliği zaman içinde nasıl değişir?

    A (attack)  : 0'dan 1'e çıkış süresi (sn). Kısa = vurmalı, uzun = yaylı.
    D (decay)   : 1'den sustain seviyesine iniş süresi (sn).
    S (sustain) : nota basılı kaldıkça durulan seviye (0..1, süre değil!).
    R (release) : nota bırakılınca 0'a iniş süresi (sn). Burada notanın sonuna yerleşir.
    n: toplam uzunluk (örnek). Çok kısa notalarda süreler orantılı kısaltılır.
    """
    na, nd, nr = samples(a), samples(d), samples(r)
    total = na + nd + nr
    if total > n:  # nota zarftan kısa: hepsini aynı oranda sıkıştır
        k = n / total
        na, nd, nr = int(na * k), int(nd * k), int(nr * k)
    ns = n - na - nd - nr
    env = np.concatenate([
        np.linspace(0, 1, na, endpoint=False),
        np.linspace(1, s, nd, endpoint=False),
        np.full(ns, s),
        np.linspace(s, 0, nr),
    ])
    return env[:n] if len(env) >= n else np.pad(env, (0, n - len(env)))


def decay(n, time):
    """Üstel sönüm: 1'den başlar, 'time' saniyede ~%37'ye (1/e) iner. Vurmalı sesler için."""
    return np.exp(-np.arange(n) / (time * SR))


def sweep(f0, f1, n, curve="exp"):
    """Frekans süpürmesi: n örnek boyunca f0'dan f1'e. 'exp' kulağa düzgün gelir
    (kulak frekansı oranlarla duyar: 100->200 ile 1000->2000 aynı 'mesafe')."""
    k = np.linspace(0, 1, n)
    if curve == "exp":
        return f0 * (f1 / f0) ** k
    return f0 + (f1 - f0) * k


# ---------------------------------------------------------------- BOZUCULAR VE FİLTRE
def bitcrush(x, bits=4):
    """Bit derinliğini düşürür: dalga sadece 2^bits farklı seviyede olabilir.
    Basamaklı dalga = sert, kirli, 8-bit konsol sesi."""
    levels = 2 ** (bits - 1)
    return np.round(x * levels) / levels


def downsample(x, factor=4):
    """Örnekleme hızını taklit eder: her 'factor' örnekte bir değer alır ve tutar.
    48 kHz / 4 = 12 kHz gibi davranır; tiz kısım metalik, 'aliasing'li olur."""
    held = x[::factor]
    return np.repeat(held, factor)[:len(x)]


def lowpass(x, cutoff):
    """Tek kutuplu (one-pole) alçak geçiren filtre: tizleri yumuşatır.

    Klasik formül: y[n] = y[n-1] + a * (x[n] - y[n-1]),  a = 1 - e^(-2π·fc/SR)
    Yani çıkış, girişi her örnekte 'a' oranında kovalar; hızlı titreşimler (tiz)
    yakalanamadan söner. Python'da örnek örnek döngü yavaş olduğu için aynı filtreyi
    eşdeğer yoldan uyguluyoruz: filtrenin 'dürtü cevabı' a·(1-a)^k dizisidir,
    sinyali bu diziyle konvolüsyona sokmak aynı sonucu verir. Dizi, değeri
    milyonda birin altına düşünce kesilir (fark duyulmaz).
    """
    a = 1.0 - np.exp(-2.0 * np.pi * cutoff / SR)
    if a >= 1.0:
        return x.copy()
    length = int(np.ceil(np.log(1e-6) / np.log(1.0 - a))) + 1
    kernel = a * (1.0 - a) ** np.arange(length)
    return _convolve(x, kernel)[:len(x)]


def highpass(x, cutoff):
    """Yüksek geçiren: sinyalden alçak geçirilmiş halini çıkarınca geriye tizler kalır."""
    return x - lowpass(x, cutoff)


def _convolve(x, k):
    """Uzun sinyallerde FFT ile hızlı konvolüsyon (sonuç aynı, sadece hesap yolu farklı)."""
    n = len(x) + len(k) - 1
    if len(x) * len(k) < 4_000_000:
        return np.convolve(x, k)
    size = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(k, size), size)[:n]


def drive(x, amount=2.0):
    """Yumuşak saturasyon (tanh): dalganın tepelerini yuvarlar, yeni harmonikler ekler.
    Sinüs kick'i telefonda duyulur hale getirmenin yolu budur."""
    return np.tanh(x * amount) / np.tanh(amount)


# ---------------------------------------------------------------- TEPE KONTROLÜ
def soft_limit(x, ceiling=CEILING, knee=0.7):
    """Yumuşak limiter: 'knee' seviyesinin altına dokunmaz, üstünü tanh ile bükerek
    'ceiling'e asla ulaşmayacak şekilde sıkıştırır. Sert kesmeden (clipping) farkı:
    dalga köşelenmez, cızırtı olmaz."""
    k = knee * ceiling
    y = x.copy()
    over = np.abs(x) > k
    room = ceiling - k
    y[over] = np.sign(x[over]) * (k + room * np.tanh((np.abs(x[over]) - k) / room))
    return y


def fade(x, fade_in=0.002, fade_out=0.002):
    """Başa ve sona çok kısa ses açma/kısma. Ses sıfır olmayan bir değerde aniden
    başlar ya da biterse 'tık' duyulur; 2 ms'lik geçiş bunu siler."""
    y = x.copy()
    ni, no = min(samples(fade_in), len(y)), min(samples(fade_out), len(y))
    if ni:
        y[:ni] *= np.linspace(0, 1, ni)
    if no:
        y[-no:] *= np.linspace(1, 0, no)
    return y


def silence(seconds):
    return np.zeros(samples(seconds))


def mix(*parts):
    """Farklı uzunluktaki sesleri üst üste koyar (hepsi 0. örnekten başlar)."""
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[:len(p)] += p
    return out
