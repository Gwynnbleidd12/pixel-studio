"""fx: hazır bir sesi (ya da müziğin bir parçasını) zamanda bozan efektler.

Hepsi girdiyle AYNI UZUNLUKTA yeni bir dizi döndürür; böylece müziğin içine
uygulandığında sonraki ölçüler kaymaz. Konumlar örnek (sample) cinsindendir;
kare kullanmak için synth.frame_to_sample(kare) ile çevir.
"""
import numpy as np
from .synth import SR, samples, fade


def stutter(x, start, seg_len, repeats, smooth=0.002):
    """Kekeleme: x[start : start+seg_len] parçasını 'repeats' kez arka arkaya çalar,
    arkasındaki sesin üstüne yazar. DJ'lerin 'ka-ka-ka-kanal' efekti.
    smooth: her tekrarın başına/sonuna kısa fade; kesik yerlerde tık olmasın.
    """
    y = x.copy()
    seg = fade(x[start:start + seg_len], smooth, smooth)
    for i in range(repeats):
        a = start + i * seg_len
        if a >= len(y):
            break
        b = min(len(y), a + seg_len)
        y[a:b] = seg[:b - a]
    return y


def tape_stop(x, start, dur=0.6, tail_silence=True):
    """Bant durması: 'start' örneğinden itibaren çalma hızı 'dur' saniyede 1'den 0'a iner.

    Kasetçalar fişten çekilince ses hem yavaşlar hem kalınlaşır, çünkü bant daha
    yavaş okunur. Burada da öyle: her çıkış örneği için 'bantta neredeyiz?' sorusunu
    hız eğrisinin toplamıyla (integral) cevaplıyoruz ve o noktayı ara değerle okuyoruz.
    Hız düzgün azaldığı için ses kesik kesik değil, kayarak durur.
    """
    n = samples(dur)
    end = min(len(x), start + n)
    m = end - start
    if m <= 0:
        return x.copy()
    speed = np.linspace(1.0, 0.0, n)[:m] ** 1.5  # sona doğru daha hızlı yavaşlasın
    read = start + np.concatenate(([0.0], np.cumsum(speed[:-1])))
    y = x.copy()
    y[start:end] = np.interp(read, np.arange(len(x)), x)
    y[start:end] = fade(y[start:end], 0, 0.01)
    if tail_silence:
        y[end:] = 0.0  # bant durdu: sonrası sessiz
    return y


def drop_beat(x, start, length, smooth=0.003):
    """Bir vuruşu (ya da herhangi bir aralığı) susturur. Sessizliğin kenarları
    kısa fade ile yumuşatılır. Müzikte 'nefes' anı: bir sonraki vuruş daha sert gelir."""
    y = x.copy()
    a, b = max(0, start), min(len(y), start + length)
    s = samples(smooth)
    y[a:b] = 0.0
    if s and a - s >= 0:
        y[a - s:a] *= np.linspace(1, 0, s)
    if s and b + s <= len(y):
        y[b:b + s] *= np.linspace(0, 1, s)
    return y
