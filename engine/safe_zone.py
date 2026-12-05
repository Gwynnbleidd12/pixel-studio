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

İKİ KONTROL (check)
  a) güvenli kutunun dışına taşan öğe
  b) iki yazı/HUD öğesinin çakışması ya da aralarında MIN_GAP (4) pikselden az boşluk
  Filigran (EXEMPT adları) ikisinden de muaftır: en altta, arayüzün altında kalabilir.

YERLEŞİM BANTLARI (video 003'ten itibaren; use_layout("v2") ile açılır)
  TOP_BAND    y 68-130   hud_badge (sol üst) + yazı kutusu (altında)
  MID_BAND    y 130-275  sahne öğeleri, şemalar, budget_bar, oklar, etiketler
  BOTTOM_BAND y 280-312  chapter_tag (sol), fps_counter (sağ, x <= 240)
  layout "v1" (varsayılan): eski videoların konumları, hiçbir şey değişmez.
  layout "v2": props'taki HUD fonksiyonları xy verilmezse konumu bantlardan alır.

STİL v2 DÜZEN KURALLARI (sadece style.use("v2") olan videolarda; v1'de hiç çalışmaz)
  c) aynı karede en fazla STYLE_V2["max_items"] (3) yazı/HUD öğesi
  d) yerleşik öğeler (GRID_ITEMS) bant içinde 8 px ızgarada: sol ya da sağ kenar güvenli
     kutunun kenarından, üst ya da alt kenar bandın kenarından 8'in katı uzaklıkta
     (alt/sağ kenarda gölge için 2 px pay)
  e) ekranda en fazla 1 amber vurgu: set_accent(p["accent"]) çağrıldıysa, amber piksel
     içeren öğeler sayılır
  Hepsi uyarıdır; --strict-safe ile hata olur.
"""
import functools
import contextlib
import numpy as np
from PIL import Image, ImageDraw
from . import style

SAFE = (17, 68, 240, 312)          # x0, y0, x1, y1 (270x480 tuvalde, sınırlar dahil)
SAFE_1080 = {"top": 270, "bottom": 670, "left": 65, "right": 120}

TOP_BAND = (17, 68, 240, 130)
MID_BAND = (17, 130, 240, 275)
BOTTOM_BAND = (17, 280, 240, 312)
BANDS = {"top": TOP_BAND, "mid": MID_BAND, "bottom": BOTTOM_BAND}
MIN_GAP = 4                               # iki yazı/HUD öğesi arasında en az boşluk (tuval pikseli)
EXEMPT = {"filigran", "watermark"}        # kontrolden muaf (arayüzün altında kalabilir)
HUD_H = 21                                # props.HUD_H ile aynı (çip yüksekliği)

_layout = "v1"


def use_layout(name):
    """'v1' = eski konumlar (belirtmeyen her video), 'v2' = bant düzeni (003'ten itibaren)."""
    global _layout
    assert name in ("v1", "v2"), name
    _layout = name


def layout():
    return _layout


def default_xy(kind, w=0):
    """v2 düzeninde HUD öğelerinin varsayılan sol üst köşesi. w: öğenin genişliği
    (sağa yaslananlar için). v1'de None döner: fonksiyon kendi eski varsayılanını kullanır."""
    if _layout != "v2":
        return None
    x0, y0, x1, y1 = SAFE
    return {
        "hud_badge": (x0, TOP_BAND[1]),
        "chapter_tag": (x0, BOTTOM_BAND[3] - HUD_H - 1),          # alt çizgisiyle birlikte 312'de biter
        "fps_counter": (x1 - w, BOTTOM_BAND[3] - HUD_H + 1),
        "budget_bar": (x0 + 1, MID_BAND[1] + 22),                  # üstteki "temsili" notu bandın içinde
        "textbox": (x0 + 1, TOP_BAND[1] + HUD_H + MIN_GAP + 1),
    }[kind]


def textbox_rect(lines=2, bar_h=9, line_h=18, pad=6):
    """v2 düzeninde yazı kutusu (y2k_window kutusu). Rozetin altından başlar; satır
    sayısına göre uzar. 1 satır TOP_BAND'e sığar, 2+ satır MID_BAND'in üstüne taşar
    (o durumda sahne öğeleri kutunun altından başlamalı)."""
    x, y = default_xy("textbox") if _layout == "v2" else (SAFE[0] + 1, TOP_BAND[1] + HUD_H + MIN_GAP + 1)
    return (x, y, SAFE[2] - 1, y + bar_h + pad + lines * line_h)

_frame = None      # şu an kaydedilen kare (None = kayıt kapalı)
_depth = 0         # iç içe çağrı derinliği
_records = []      # (kare, ad, (x0, y0, x1, y1), maske): maske = kutu içinde değişen pikseller (ya da None)
_accent = None     # amber rengi (set_accent); None = vurgu sayımı kapalı
_accent_hits = {}  # kare -> amber içeren kayıtların sırası
ACCENT_MIN = 40    # bir öğenin "amber vurgu" sayılması için en az amber piksel (pencere düğmesi ~12, oynat ikonu ~25 sayılmaz; amber yazı 200+)
GRID_ITEMS = {"hud_badge", "chapter_tag", "fps_counter", "yazı kutusu", "budget_bar"}


def set_accent(rgb):
    """Stil v2 'tek amber vurgu' kuralı için amber rengini bildirir (p["accent"])."""
    global _accent
    _accent = tuple(int(c) for c in rgb) if rgb is not None else None


def _record(name, box, mask, after=None):
    _records.append((_frame, name, box, mask))
    if _accent is not None and after is not None:
        sub = after[box[1]:box[3] + 1, box[0]:box[2] + 1]
        hit = np.all(sub == np.array(_accent, sub.dtype), axis=-1)
        if mask is not None:
            hit &= mask
        if int(hit.sum()) >= ACCENT_MIN:
            _accent_hits.setdefault(_frame, set()).add(len(_records) - 1)


@contextlib.contextmanager
def quiet():
    """İçindeki çizimler ayrı kayıt olmaz (bir öğeyi parça parça çizen kod için;
    ardından report_diff ile tek kayıt verilir)."""
    global _depth
    _depth += 1
    try:
        yield
    finally:
        _depth -= 1


def report_diff(name, before, after):
    """before/after (numpy) farkını tek öğe olarak kaydeder (kayıt açıksa ve iç içe değilse)."""
    if _frame is None or _depth > 0:
        return
    box, mask = _diff_box(before, after)
    if box is not None:
        _record(name, box, mask, after)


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
    _accent_hits.clear()


def report(name, rect, mask=None):
    """Elle kayıt: dikdörtgeni bilinen bir öğe için (ör. yeni resim döndüren fonksiyonlar).
    mask: kutu boyutunda bool dizi (çizilen pikseller); yoksa kutunun tamamı sayılır."""
    if _frame is not None:
        _record(name, tuple(int(v) for v in rect), mask)


def _diff_box(before, after):
    """Değişen piksellerin kutusu ve kutu içindeki maskesi; değişiklik yoksa (None, None)."""
    diff = np.any(before != after, axis=-1)
    ys, xs = np.nonzero(diff)
    if len(xs) == 0:
        return None, None
    box = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    return box, diff[box[1]:box[3] + 1, box[0]:box[2] + 1]


def _bbox(before, after):
    return _diff_box(before, after)[0]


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
            after = np.array(img)
            box, mask = _diff_box(before, after)
            if box is not None:
                _record(name, box, mask, after)
            return out
        return wrapper
    return deco


def violations(safe=SAFE):
    """Güvenli kutunun dışına taşan kayıtlar (muaf adlar hariç)."""
    return [r[:3] for r in _records if r[1] not in EXEMPT and not is_inside(r[2], safe)]


def gap(a, b):
    """İki dikdörtgen arasındaki boşluk (piksel). Kesişiyorlarsa -1, değiyorlarsa 0."""
    dx = max(b[0] - a[2] - 1, a[0] - b[2] - 1)
    dy = max(b[1] - a[3] - 1, a[1] - b[3] - 1)
    if dx < 0 and dy < 0:
        return -1
    return max(dx, dy)


def _pixel_gap(a, b, min_gap):
    """İki kaydın ÇİZİLEN pikselleri arasındaki boşluk (Chebyshev). Kutular kaba kalır:
    sağ üstte küçük notu olan bir çubuğun kutusu, soldaki etiketi de içine alır. Burada
    A'nın maskesi 1'er piksel büyütülür; B'ye ilk değdiği adım boşluğu verir.
    -1 = çakışıyor, 0 = değiyor, k = arada k piksel. min_gap ya da üstü: yeterince uzak."""
    (ba, ma), (bb, mb) = a, b
    x0, y0 = min(ba[0], bb[0]) - min_gap, min(ba[1], bb[1]) - min_gap
    x1, y1 = max(ba[2], bb[2]) + min_gap, max(ba[3], bb[3]) + min_gap
    A = np.zeros((y1 - y0 + 1, x1 - x0 + 1), bool)
    B = np.zeros_like(A)
    A[ba[1] - y0:ba[3] - y0 + 1, ba[0] - x0:ba[2] - x0 + 1] = True if ma is None else ma
    B[bb[1] - y0:bb[3] - y0 + 1, bb[0] - x0:bb[2] - x0 + 1] = True if mb is None else mb
    for r_ in range(min_gap + 1):
        if r_:
            g = A.copy()          # 1 piksel büyüt (8 komşu)
            g[1:] |= A[:-1]; g[:-1] |= A[1:]
            g[:, 1:] |= g[:, :-1].copy(); g[:, :-1] |= g[:, 1:].copy()
            A = g
        if np.any(A & B):
            return r_ - 1
    return min_gap


def collisions(min_gap=MIN_GAP):
    """Aynı karede çakışan ya da min_gap'ten yakın öğe çiftleri: (kare, ad1, ad2, boşluk).
    Önce kutular karşılaştırılır (hızlı); yakın olanlarda çizilen pikseller ölçülür."""
    by_frame = {}
    for f, name, box, mask in _records:
        if name not in EXEMPT:
            by_frame.setdefault(f, []).append((name, box, mask))
    out = []
    for f, items in by_frame.items():
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                (n1, b1, m1), (n2, b2, m2) = items[i], items[j]
                if gap(b1, b2) >= min_gap:
                    continue
                g = _pixel_gap((b1, m1), (b2, m2), min_gap)
                if g < min_gap:
                    a_, b_ = sorted((n1, n2))
                    out.append((f, a_, b_, g))
    return out


def _band_of(box):
    """Öğenin üst kenarının düştüğü bant (yoksa None)."""
    for b in (TOP_BAND, MID_BAND, BOTTOM_BAND):
        if b[1] <= box[1] <= b[3]:
            return b
    return None


def on_grid(box, grid=8, slack=2):
    """Kutu 8 px ızgarada mı? Sol kenar güvenli kutunun solundan ya da sağ kenar sağından;
    üst kenar bandın üstünden ya da alt kenar altından 8'in katı. Alt/sağda gölge payı."""
    band = _band_of(box)
    if band is None:
        return False
    x_ok = (box[0] - SAFE[0]) % grid == 0 or any((SAFE[2] - box[2] + s) % grid == 0 for s in range(slack + 1))
    y_ok = (box[1] - band[1]) % grid == 0 or any((band[3] - box[3] + s) % grid == 0 for s in range(slack + 1))
    return x_ok and y_ok


def v2_rules():
    """Stil v2 düzen kuralları: (kalabalık kareler, ızgara dışı öğeler, çok amberli kareler).
    v1 stilinde boş döner."""
    if style.current() != "v2":
        return {}, {}, {}
    max_items, grid, max_accent = style.v2("max_items"), style.v2("grid"), style.v2("max_accent")
    count, off_grid = {}, {}
    for f, name, box, mask in _records:
        if name in EXEMPT:
            continue
        count[f] = count.get(f, 0) + 1
        if name in GRID_ITEMS and not on_grid(box, grid):
            off_grid.setdefault(name, {"frames": [], "box": box})["frames"].append(f)
    crowded = {f: n for f, n in count.items() if n > max_items}
    accents = {f: len(ix) for f, ix in _accent_hits.items() if len(ix) > max_accent}
    return crowded, off_grid, accents


def _ranges(frames):
    frames = sorted(set(frames))
    out, start = [], frames[0]
    for a, b in zip(frames, frames[1:] + [None]):
        if b != a + 1:
            out.append(f"{start}" if start == a else f"{start}-{a}")
            start = b
    return ", ".join(out)


def check(strict=False, safe=SAFE, fps=None, min_gap=MIN_GAP, quiet=False):
    """İki tür UYARI yazar: (a) güvenli kutunun dışına taşan öğe, (b) çakışan ya da
    min_gap'ten yakın öğe çifti. Kare aralıkları ve en geniş kutu / en küçük boşlukla.
    strict=True: uyarı varsa hata verir (RuntimeError). Döndürür: (taşan, çakışan) listeleri."""
    out_items = {}
    for f, name, (x0, y0, x1, y1) in violations(safe):
        e = out_items.setdefault(name, {"frames": [], "box": [x0, y0, x1, y1]})
        e["frames"].append(f)
        b = e["box"]
        e["box"] = [min(b[0], x0), min(b[1], y0), max(b[2], x1), max(b[3], y1)]
    pairs = {}
    for f, n1, n2, g in collisions(min_gap):
        e = pairs.setdefault((n1, n2), {"frames": [], "gap": g})
        e["frames"].append(f)
        e["gap"] = min(e["gap"], g)
    if not quiet:
        for name, e in out_items.items():
            x0, y0, x1, y1 = e["box"]
            print(f"UYARI güvenli alan: '{name}' kare {_ranges(e['frames'])} "
                  f"-> kutu ({x0}, {y0}, {x1}, {y1}), güvenli {safe}")
        for (n1, n2), e in pairs.items():
            what = "çakışıyor" if e["gap"] < 0 else f"arası {e['gap']} px (< {min_gap})"
            print(f"UYARI yerleşim: '{n1}' ile '{n2}' {what}, kare {_ranges(e['frames'])}")
    crowded, off_grid, accents = v2_rules()
    if not quiet:
        if crowded:
            print(f"UYARI düzen (v2): {style.v2('max_items')}'ten fazla öğe, kare {_ranges(list(crowded))} "
                  f"(en çok {max(crowded.values())})")
        for name, e in off_grid.items():
            print(f"UYARI düzen (v2): '{name}' 8 px ızgarada değil, kare {_ranges(e['frames'])} -> kutu {e['box']}")
        if accents:
            print(f"UYARI düzen (v2): ekranda birden çok amber vurgu, kare {_ranges(list(accents))}")
        if not (out_items or pairs or crowded or off_grid or accents):
            print(f"güvenli alan: {len(_records)} kayıt, taşma ve çakışma yok"
                  + (" (v2 düzen kuralları da tamam)" if style.current() == "v2" else ""))
    v2_bad = len(crowded) + len(off_grid) + len(accents)
    if strict and (out_items or pairs or v2_bad):
        raise RuntimeError(f"--strict-safe: {len(out_items)} öğe güvenli alanın dışında, "
                           f"{len(pairs)} çift çakışıyor ya da çok yakın"
                           + (f", {v2_bad} v2 düzen uyarısı" if v2_bad else ""))
    return out_items, pairs


def overlay(img, safe=SAFE, line=(255, 255, 255), shade=0.55, bands=None):
    """Önizleme kopyası: kapalı alanlar yarı saydam koyu bant, güvenli kutu ince çizgi.
    bands=True (v2 düzeninde varsayılan): bant sınırları da kesikli çizgiyle.
    Sadece kontrol içindir; final render'a girmez (palet dışı renk kullanır)."""
    arr = np.array(img.convert("RGB")).astype(np.float32)
    H, W = arr.shape[:2]
    mask = np.ones((H, W), bool)
    mask[safe[1]:safe[3] + 1, safe[0]:safe[2] + 1] = False
    arr[mask] *= (1 - shade)
    out = Image.fromarray(arr.astype(np.uint8))
    d = ImageDraw.Draw(out)
    d.rectangle((safe[0] - 1, safe[1] - 1, safe[2] + 1, safe[3] + 1), outline=line)
    if bands if bands is not None else _layout == "v2":
        for y in sorted({TOP_BAND[3], MID_BAND[3], BOTTOM_BAND[1]}):
            for x in range(safe[0], safe[2] + 1, 4):
                d.point((x, y), fill=line)
                d.point((x + 1, y), fill=line)
    return out
