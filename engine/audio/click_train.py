"""click_train: hızı zamanla değişen tık dizisi.

Fikir: "Saniyede kaç tık?" sorusunun cevabı (rate) zamanla değişiyor: 2'den 60'a.
Saf yöntem "bir sonraki tık, şu anki aralık kadar sonra" demek olurdu; ama hız sürekli
değişirken bu yöntem aralıkları yanlış hesaplar ve hızlanma kesik kesik duyulur.

Doğru yöntem bir FAZ sayacı: her örnekte faz rate/SR kadar artar (synth.phase ile aynı
mantık). Faz her tam sayıyı geçtiğinde (1.0, 2.0, 3.0...) bir tık çalınır. Hız değişince
sadece fazın artış hızı değişir; faz asla geri dönmez ya da zıplamaz, yani dizi FAZ
SÜREKLİ'dir. Sonuç: pürüzsüz bir hızlanma, çıtırtı yok.

Algı eşiği: Saniyede ~20 tıkın üstünde kulak tıkları tek tek ayıramaz, bir TON duymaya
başlar (saniyede 60 tık = 60 Hz'lik vızıltı). Bu, videoda "saniyede 60 kare" fikrini
kulakla anlatmanın yolu: kare hızı arttıkça tıklar bir sese dönüşür.
"""
import numpy as np
from .synth import SR, FPS, spf, samples
from . import sfx


def rate_curve(r0, r1, n, curve="exp"):
    """n örnek boyunca r0'dan r1'e hız eğrisi. 'exp' = her saniye aynı ORANDA hızlanır
    (2->4->8...), kulağa düzgün gelir. 'linear' = her saniye aynı MİKTARDA hızlanır."""
    k = np.linspace(0, 1, n)
    if curve == "exp":
        return r0 * (r1 / r0) ** k
    return r0 + (r1 - r0) * k


def click_train(r0=2.0, r1=60.0, seconds=8.0, curve="exp", tick=None, rate=None):
    """Tık dizisini üretir.

    r0, r1  : başlangıç ve bitiş hızı (tık/saniye)
    seconds : süre
    tick    : her tıkta çalınacak ses (varsayılan sfx.tick())
    rate    : kendi hız dizini vermek istersen (uzunluğu = örnek sayısı); r0/r1/curve yok sayılır

    Döndürür: (ses, tık_örnekleri)
      tık_örnekleri: her tıkın başladığı örnek. Görüntü tarafı bunu kareye çevirip
      (örnek // spf(fps)) aynı anda bir şey yakıp söndürebilir. Ses ve görüntü aynı listeden.
    """
    if rate is None:
        n = samples(seconds)
        rate = rate_curve(r0, r1, n, curve)
    else:
        n = len(rate)  # hız dizisi verildiyse uzunluğu o belirler, 'seconds' değil
    tick = sfx.tick() if tick is None else tick
    ph = np.concatenate(([0.0], np.cumsum(rate[:-1]) / SR))  # faz: kaç tık 'geçti'
    # faz tam sayı sınırını geçtiği örnekler: floor(faz) bir arttığı yerler.
    # İlk tık 0. örnekte (faz 0'da başlıyor).
    whole = np.floor(ph).astype(np.int64)
    starts = np.concatenate(([0], np.nonzero(np.diff(whole))[0] + 1))
    out = np.zeros(n + len(tick))
    for s in starts:                     # her tıkı kendi yerine üst üste ekle
        out[s:s + len(tick)] += tick
    return out[:n], starts


def tick_frames(tick_samples, fps=FPS):
    """Tık örneklerini video karelerine çevirir (30 fps'de her kare 1600 örnek)."""
    return (np.asarray(tick_samples) // spf(fps)).astype(int)
