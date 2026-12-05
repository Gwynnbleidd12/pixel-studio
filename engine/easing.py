"""easing: hareketin hızlanma ve yavaşlama eğrileri.

t 0'dan 1'e giden ilerleme. Eğri, "bu anda yolun ne kadarı alındı?" sorusuna cevap verir:
  linear        sabit hız; mekanik görünür
  ease_out      hızlı başlar, yavaşlayarak durur; yerine oturan öğeler için (giriş)
  ease_in       yavaş başlar, hızlanarak gider; çıkan öğeler için
  ease_in_out   yavaş-hızlı-yavaş; kamera hareketi, kaydırma
  ease_out_back hedefi biraz geçer ve geri döner (overshoot); 'tık' diye oturma hissi

Pixel art kuralı: konum EN SONDA tam piksele yuvarlanır. Yarım pikselde duran bir öğe
nearest-neighbor ile bir karede bir yana, sonraki karede öbür yana kayar: titrer.
tween() bu yüzden tam sayı döndürür (ipx=False ile ondalık alınabilir).
"""


def clamp01(t):
    return 0.0 if t < 0 else (1.0 if t > 1 else t)


def linear(t):
    return clamp01(t)


def ease_in_quad(t):
    t = clamp01(t)
    return t * t


def ease_out_quad(t):
    t = clamp01(t)
    return 1 - (1 - t) * (1 - t)


def ease_in_out_quad(t):
    t = clamp01(t)
    return 2 * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 2 / 2


def ease_in_cubic(t):
    t = clamp01(t)
    return t ** 3


def ease_out_cubic(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def ease_in_out_cubic(t):
    t = clamp01(t)
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_out_back(t, overshoot=1.2):
    """Hedefi biraz geçip geri dönen eğri. overshoot: taşma miktarı (1.70158 klasik değer;
    pixel'de 1.0-1.4 yeterli, fazlası titreme gibi görünür)."""
    t = clamp01(t)
    c3 = overshoot + 1
    return 1 + c3 * (t - 1) ** 3 + overshoot * (t - 1) ** 2


# kısa adlar
ease_in, ease_out, ease_in_out = ease_in_cubic, ease_out_cubic, ease_in_out_cubic

EASINGS = {
    "linear": linear,
    "ease_in_quad": ease_in_quad, "ease_out_quad": ease_out_quad, "ease_in_out_quad": ease_in_out_quad,
    "ease_in_cubic": ease_in_cubic, "ease_out_cubic": ease_out_cubic, "ease_in_out_cubic": ease_in_out_cubic,
    "ease_in": ease_in, "ease_out": ease_out, "ease_in_out": ease_in_out, "ease_out_back": ease_out_back,
}


def progress(frame, start, end):
    """frame'in [start, end] aralığındaki ilerlemesi (0..1, dışarıda kırpılır)."""
    if end <= start:
        return 1.0 if frame >= end else 0.0
    return clamp01((frame - start) / (end - start))


def tween(frame, start, end, a, b, ease=ease_out, ipx=True):
    """start..end karelerinde a'dan b'ye. a ve b sayı ya da (x, y) olabilir.
    ease: fonksiyon ya da EASINGS adı. ipx=True: sonuç tam piksele yuvarlanır."""
    fn = EASINGS[ease] if isinstance(ease, str) else ease
    k = fn(progress(frame, start, end))
    if isinstance(a, (tuple, list)):
        v = tuple(x + (y - x) * k for x, y in zip(a, b))
        return tuple(int(round(c)) for c in v) if ipx else v
    v = a + (b - a) * k
    return int(round(v)) if ipx else v
