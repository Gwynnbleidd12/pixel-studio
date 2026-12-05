"""safe_zone: Reels/Shorts/TikTok arayüzünün kapatmadığı güvenli alan.

SORUN: Telefon uygulamaları videonun üstüne kendi arayüzünü çizer: üstte başlık ve
sekmeler, altta açıklama, müzik ve yorum çubuğu, sağda beğen/yorum/paylaş düğmeleri.
Oraya konan yazı izleyiciye görünmez. En katı ölçü Instagram Reels'te; onu esas
alırsak YouTube Shorts ve TikTok'ta da güvendeyiz.

1080x1920 çıktıda boş bırakılacak: üst 270, alt 670, sol 65, sağ 120 piksel.
270x480 tuvalde (4x büyütme öncesi) güvenli kutu: SAFE = (17, 68, 240, 312).

KULLANIM
  Yazı ve HUD çizen fonksiyonlar @tracked("ad") ile işaretlidir. Kayıt açıkken
  (begin_frame/end_frame arası) her çağrı, resimde değiştirdiği piksellerin sınır
  kutusunu "kare + ad + dikdörtgen" olarak kaydeder. Kayıt kapalıyken hiçbir şey
  yapmaz; çizim piksel piksel aynıdır.

      safe_zone.begin_frame(f); img = frame(f); safe_zone.end_frame()
      ...
      safe_zone.check(strict="--strict-safe" in sys.argv)   # uyarıları yazar

  İç içe çağrılar (hud_badge -> draw_text) tek kayıt olur: en dıştaki ad yazılır.
  overlay(img): önizleme için güvenli kutuyu ve kapalı alanları gösterir (final render'a girmez).
"""
import functools
import numpy as np
from PIL import Image, ImageDraw

SAFE = (17, 68, 240, 312)          # x0, y0, x1, y1 (270x480 tuvalde, sınırlar dahil)
SAFE_1080 = {"top": 270, "bottom": 670, "left": 65, "right": 120}

_frame = None      # şu an kaydedilen kare (None = kayıt kapalı)
_depth = 0         # iç içe çağrı derinliği
_records = []      # (kare, ad, (x0, y0, x1, y1))


def is_inside(rect, safe=SAFE):
    """rect (x0, y0, x1, y1, sınırlar dahil) güvenli kutunun tamamen içinde mi?"""
    x0, y0, x1, y1 = rect
    return x0 >= safe[0] and y0 >= safe[1] and x1 <= safe[2] and y1 <= safe[3]


def begin_frame(f):
    global _frame
    _frame = f


def end_frame():
    global _frame
    _frame = None


def reset():
    _records.clear()


def report(name, rect):
    """Elle kayıt: dikdörtgeni bilinen bir öğe için (ör. yeni resim döndüren fonksiyonlar)."""
    if _frame is not None:
        _records.append((_frame, name, tuple(int(v) for v in rect)))


def _bbox(before, after):
    diff = np.any(before != after, axis=-1)
    ys, xs = np.nonzero(diff)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def tracked(name):
    """İlk argümanı PIL resmi olan çizim fonksiyonları için dekoratör. Kayıt açıkken
    çağrı öncesi ve sonrası resmi karşılaştırır, değişen bölgenin kutusunu kaydeder."""
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(img, *args, **kwargs):
            global _depth
            if _frame is None or _depth > 0 or not isinstance(img, Image.Image):
                _depth += 1
                try:
                    return fn(img, *args, **kwargs)
                finally:
                    _depth -= 1
            before = np.array(img)
            _depth += 1
            try:
                out = fn(img, *args, **kwargs)
            finally:
                _depth -= 1
            box = _bbox(before, np.array(img))
            if box is not None:
                _records.append((_frame, name, box))
            return out
        return wrapper
    return deco


def violations(safe=SAFE):
    return [r for r in _records if not is_inside(r[2], safe)]


def _ranges(frames):
    frames = sorted(set(frames))
    out, start = [], frames[0]
    for a, b in zip(frames, frames[1:] + [None]):
        if b != a + 1:
            out.append(f"{start}" if start == a else f"{start}-{a}")
            start = b
    return ", ".join(out)


def check(strict=False, safe=SAFE, fps=None):
    """Kutunun dışına taşan her öğe için UYARI yazar (öğe adı, kareler, en geniş taşma).
    strict=True: uyarı varsa hata verir (RuntimeError). Uyarı sayısını döndürür."""
    bad = violations(safe)
    by_name = {}
    for f, name, (x0, y0, x1, y1) in bad:
        e = by_name.setdefault(name, {"frames": [], "box": [x0, y0, x1, y1]})
        e["frames"].append(f)
        b = e["box"]
        e["box"] = [min(b[0], x0), min(b[1], y0), max(b[2], x1), max(b[3], y1)]
    for name, e in by_name.items():
        x0, y0, x1, y1 = e["box"]
        print(f"UYARI güvenli alan: '{name}' kare {_ranges(e['frames'])} "
              f"-> kutu ({x0}, {y0}, {x1}, {y1}), güvenli {safe}")
    if not bad:
        print(f"güvenli alan: {len(_records)} kayıt, taşma yok")
    if strict and bad:
        raise RuntimeError(f"--strict-safe: {len(by_name)} öğe güvenli alanın dışında")
    return len(by_name)


def overlay(img, safe=SAFE, line=(255, 255, 255), shade=0.55):
    """Önizleme kopyası: kapalı alanlar yarı saydam koyu bant, güvenli kutu ince çizgi.
    Sadece kontrol içindir; final render'a girmez (palet dışı renk kullanır)."""
    arr = np.array(img.convert("RGB")).astype(np.float32)
    H, W = arr.shape[:2]
    mask = np.ones((H, W), bool)
    mask[safe[1]:safe[3] + 1, safe[0]:safe[2] + 1] = False
    arr[mask] *= (1 - shade)
    out = Image.fromarray(arr.astype(np.uint8))
    ImageDraw.Draw(out).rectangle((safe[0] - 1, safe[1] - 1, safe[2] + 1, safe[3] + 1), outline=line)
    return out
