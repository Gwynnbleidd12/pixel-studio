"""pixelkit: kanalın pixel çizim motoru.

Fikir: Her şey düşük çözünürlükte (ör. 180x320) ve sadece paletteki renklerle çizilir.
En sonda "nearest neighbor" ile büyütülür; böylece pikseller keskin kalır.
"""
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import math, os
from .safe_zone import tracked   # güvenli alan ölçümü (kayıt kapalıyken etkisiz)
from . import style

# Yollar bu dosyanın konumundan bulunur; komut hangi klasörden çalıştırılırsa çalıştırılsın aynı kalır.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, "fonts")
OUTPUT_DIR = os.path.join(ROOT, "output")

# ---------------------------------------------------------------- PALETLER
def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

# Her palet aynı rol isimlerini kullanır: sahne kodu rol ister, renk paletten gelir.
PALETTES = {
    "blood_coal": {  # bordo / siyah / kahve / kemik - gotik
        "name": "A · Blood & Coal",
        "bg0": "#0b0809", "bg1": "#1a1113", "bg2": "#2e1a1e",
        "mid": "#4a2a2a", "brown": "#6e4630",
        "main": "#7a1f2b", "main2": "#b13a3f",
        "light": "#e7d7c1", "accent": "#e0a84e", "glow": "#f4e3a1",
        "main_dk": "#421018", "night": "#121a2b", "moon": "#a9bdd6",
    },
    "crt_green": {  # eski terminal fosforu
        "name": "B · CRT Green",
        "bg0": "#050805", "bg1": "#0b140c", "bg2": "#12261a",
        "mid": "#1d3d27", "brown": "#2c5a36",
        "main": "#2f8f4e", "main2": "#4fd46f",
        "light": "#c8ffd2", "accent": "#ffb000", "glow": "#fff2b0",
        "main_dk": "#1a5030", "night": "#08161a", "moon": "#a9d6c4",
    },
    "night_synth": {  # klasik synthwave (herkesin kullandığı - karşılaştırma için)
        "name": "C · Night Synth",
        "bg0": "#0a0716", "bg1": "#151033", "bg2": "#241a52",
        "mid": "#3b2a7a", "brown": "#5b3a9a",
        "main": "#d1357e", "main2": "#ff6fa8",
        "light": "#e8f1ff", "accent": "#35d0e0", "glow": "#fff3c4",
        "main_dk": "#721d45", "night": "#12184a", "moon": "#a9bdf0",
    },
    "rose": {  # blood_coal'ın romantik kardeşi: gece moru, şarap, gül pembesi, altın
        "name": "D · Rose",
        "bg0": "#0c0610", "bg1": "#170c1d", "bg2": "#26132e",
        "mid": "#3d1d47", "brown": "#6b3a5c",
        "main": "#8e1f3f", "main2": "#e0638a",
        "light": "#fbeee4", "accent": "#e9b44c", "glow": "#fff2cf",
        "main_dk": "#4f0f26", "night": "#1c0f2e", "moon": "#f7b9cc",
    },
}

def output_path(filename):
    """output/ içindeki tam yolu verir (alt klasör olabilir), klasör yoksa oluşturur."""
    path = os.path.join(OUTPUT_DIR, filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path

# Maskotun kimlik renkleri: hangi palet seçilirse seçilsin ten, saç ve kumaş aynı kalır.
# Pelerin, göz ve rozet ise palet rollerinden (main, accent...) gelir.
CHARACTER = {
    "skin": "#e4e2e8", "skin_sh": "#b0b4c6", "skin_dk": "#80788c",
    "hair": "#141016", "hair_hi": "#343a4e", "streak": "#cdd6e2",
    "lid": "#28161c", "fang": "#dfe8f2", "cloth": "#24222c", "cloth_hi": "#3e3c4a",
}

def pal(name):
    """Palet rolleri + maskot rolleri, RGB demetleri olarak."""
    roles = {**CHARACTER, **PALETTES[name]}
    return {k: (hx(v) if k != "name" else v) for k, v in roles.items()}

# ---------------------------------------------------------------- YAZI
# Fontsource fontları latin ve latin-ext olarak bölünmüş; Türkçe harflerin bir kısmı
# (ç ö ü ı) birinde, diğerleri (ğ ş İ) ötekinde. Her harf için glifi olan fontu seçeriz.
_FONT_FILES = {
    "title": ["pixelify-sans-latin-700.ttf", "pixelify-sans-latin-ext-700.ttf"],
    "body": ["pixelify-sans-latin-400.ttf", "pixelify-sans-latin-ext-400.ttf"],
    "retro": ["press-start-2p-latin-400.ttf", "press-start-2p-latin-ext-400.ttf"],
}
_cache = {}

def _fonts(kind, size):
    key = (kind, size)
    if key not in _cache:
        from fontTools.ttLib import TTFont
        out = []
        for f in _FONT_FILES[kind]:
            p = os.path.join(FONT_DIR, f)
            out.append((ImageFont.truetype(p, size), set(TTFont(p).getBestCmap())))
        _cache[key] = out
    return _cache[key]

def _pick(kind, size, ch):
    for font, cmap in _fonts(kind, size):
        if ord(ch) in cmap:
            return font
    return _fonts(kind, size)[0][0]

# Pixelify'ın "B" harfi "G" gibi okunuyor (sol köşeler yuvarlak, orta çubuk kapanmıyor).
# Bu harfi elle çizeriz. Satırlar (desen, kaç kez tekrar) çiftleridir; "#" dolu pikseldir.
# Anahtar: (kind, size, harf) -> (x kayması, y kayması, satırlar). Harf genişliği yine fonttan
# gelir, bu yüzden text_width ve hizalama değişmez. Tabloda olmayan boyutlar fontu kullanır.
_GLYPH_OVERRIDES = {
    ("title", 16, "B"): (1, 4, [("#######.", 1), ("########", 1), ("##....##", 2), ("#######.", 2),
                                ("##....##", 3), ("########", 1), ("#######.", 1)]),
    # "C" 16 boyutta "G" gibi okunuyor (alt kolu içe kıvrık): düz ve açık ağızlı C
    ("title", 16, "C"): (1, 4, [(".#######", 1), ("########", 1), ("##......", 7), ("########", 1),
                                (".#######", 1)]),
    # "Z" 16 boyutta "2" ile aynı çiziliyor (kıvrık köşegen): düz köşegenli Z.
    # "7"nin sol üstünde çengel var, "1" ya da "ᒣ" gibi okunuyor: düz tepeli 7.
    ("title", 16, "Z"): (1, 4, [("########", 2), ("......##", 1), (".....##.", 1), ("....##..", 1),
                                ("...##...", 1), ("..##....", 1), (".##.....", 1), ("##......", 1),
                                ("########", 2)]),
    ("title", 16, "7"): (1, 4, [("########", 2), ("......##", 2), (".....##.", 2), ("....##..", 2),
                                ("...##...", 3)]),
    ("body", 16, "Z"): (1, 5, [("########", 1), ("......##", 1), (".....##.", 1), ("....##..", 2),
                               ("...##...", 1), ("..##....", 2), (".##.....", 1), ("########", 1)]),
    ("body", 16, "7"): (1, 5, [("########", 1), ("......##", 2), (".....##.", 2), ("....##..", 2),
                               ("...##...", 3)]),
    ("title", 32, "B"): (2, 9, [("############...", 3), ("####.......####", 6), ("############...", 3),
                                ("####.......####", 6), ("############...", 3)]),
    ("body", 16, "B"): (1, 5, [("######..", 1), ("##....##", 3), ("######..", 1),
                               ("##....##", 4), ("######..", 1)]),
    ("body", 32, "B"): (2, 9, [("############...", 3), ("###.........###", 6), ("############...", 3),
                               ("###.........###", 6), ("############...", 3)]),
}

# ---- Stil v2 yazı aralığı (font boşluk hatası düzeltmesi, 2026-12-06)
# Neden: Pixelify'ın küçük harfleri neredeyse eşit genişlikte (603/1000 em). "r" de tam
# genişlikte bir kutuya çizilmiş, ama sadece üstte kanca var: kancanın altında 16'da 6-7 px
# boşluk kalıyor. Boşluk karakteri ise 200/1000 em (16'da 3 px); kelime arası mürekkep
# boşluğu ~4 px. Göz "r"nin altındaki boşluğu kelime arası sanıyor ("per de", "ar kası"),
# gerçek kelime arası ise harf arasından ayırt edilmiyor ("takip et"). Fontun kerning
# tablosu (GPOS) r çiftlerini sadece 20-30/1000 em (16'da yarım piksel) sıkıştırıyor; harf
# harf çizdiğimiz ve Pillow'da raqm olmadığı için o da uygulanmıyordu, uygulansa da yetmezdi.
# Çözüm (sadece style v2; v1 videoların kareleri değişmez):
#   1. "r"nin iç sütunları çıkarıldı (kanca kısaldı): 16'da 2, 32'de 4 px daha dar.
#   2. Boşluk 16'da 3 -> 6 px, 32'de 6 -> 12 px. Ölçü (tools/font_compare.py): kelime arası
#      mürekkep boşluğu 16'da 4 -> 7 px, kelime içindeki en geniş boşluk ("r" altı) 8 -> 6 px.
#      draw_words kelimeler arasına 5 px koyuyordu; artık o da v2_space kullanır (6 px).
_V2_GLYPHS = {
    ("title", 16, "r"): (1, 7, [(".###..", 2), ("##..##", 2), ("##....", 4)]),
    ("title", 32, "r"): (2, 15, [("...######..", 3), ("###########", 1), ("####...####", 3),
                                 ("####.......", 8)]),
    ("body", 16, "r"): (1, 8, [(".###..", 1), ("##..##", 1), ("##....", 5)]),
    ("body", 32, "r"): (2, 15, [("...#####...", 3), ("###.....###", 3), ("###........", 9)]),
}
_V2_ADVANCE = {("title", 16, "r"): -2, ("title", 32, "r"): -4, ("body", 16, "r"): -2, ("body", 32, "r"): -4}


def v2_space(size):
    """Stil v2'de kelime arası boşluk (px): 16'da 6, 32'de 12."""
    return size * 3 // 8


def _v2():
    return style.current() == "v2"


def _advance(kind, size, c):
    """Harfin ilerleme genişliği: v1'de fonttan; v2'de boşluk ve dar 'r' düzeltmesiyle."""
    f = _pick(kind, size, c)
    if _v2():
        if c == " ":
            return v2_space(size)
        return f.getlength(c) + _V2_ADVANCE.get((kind, size, c), 0)
    return f.getlength(c)


def _mask(key, table):
    ck = ("mask",) + key + (id(table),)
    if ck not in _cache:
        ox, oy, spec = table[key]
        rows = [pattern for pattern, count in spec for _ in range(count)]
        mask = Image.new("1", (len(rows[0]), len(rows)))
        mask.putdata([255 if c == "#" else 0 for row in rows for c in row])
        _cache[ck] = (ox, oy, mask)
    return _cache[ck]


def _override(kind, size, ch):
    """Elle çizilmiş glif varsa (x kayması, y kayması, 1 bitlik maske) döndürür, yoksa None.
    Stil v2'de önce _V2_GLYPHS'e bakılır."""
    key = (kind, size, ch)
    if _v2() and key in _V2_GLYPHS:
        return _mask(key, _V2_GLYPHS)
    if key not in _GLYPH_OVERRIDES:
        return None
    return _mask(key, _GLYPH_OVERRIDES)

def text_width(s, kind="body", size=8, spacing=0):
    return int(sum(_advance(kind, size, c) + spacing for c in s) - spacing)

@tracked("yazı")
def draw_text(img, xy, s, color, kind="body", size=8, shadow=None, outline=None,
              spacing=0, center=False):
    """Kenarı yumuşatılmamış (fontmode '1') pixel yazı. shadow/outline renk alır."""
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    x, y = xy
    if center:
        x = x - text_width(s, kind, size, spacing) // 2

    def put(ox, oy, col):
        cx = x
        for c in s:
            f = _pick(kind, size, c)
            glyph = _override(kind, size, c)
            if glyph:
                gx, gy, mask = glyph
                d.bitmap((int(cx) + ox + gx, y + oy + gy), mask, fill=col)
            else:
                d.text((cx + ox, y + oy), c, font=f, fill=col)
            cx += _advance(kind, size, c) + spacing

    if outline:
        for ox, oy in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)]:
            put(ox, oy, outline)
    if shadow:
        put(1, 1, shadow) if not outline else put(1, 2, shadow)
    put(0, 0, color)

def wrap(s, max_w, kind="body", size=8):
    words, lines, cur = s.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if text_width(t, kind, size) <= max_w:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines

# ---------------------------------------------------------------- ÇİZİM YARDIMCILARI
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

def dither_gradient(img, box, c_top, c_bot, vertical=True):
    """İki renk arasında Bayer dither geçişi: yumuşak renk geçişi yerine retro desen."""
    x0, y0, x1, y1 = box
    px = img.load()
    h = max(1, (y1 - y0) if vertical else (x1 - x0))
    for y in range(y0, y1):
        for x in range(x0, x1):
            t = ((y - y0) if vertical else (x - x0)) / h
            px[x, y] = c_bot if t > BAYER4[y % 4, x % 4] else c_top

def dither_circle(img, cx, cy, r, col, density=0.5):
    px = img.load()
    W, H = img.size
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            if 0 <= x < W and 0 <= y < H:
                dd = math.hypot(x - cx, y - cy) / r
                if dd <= 1 and (1 - dd) * density > BAYER4[y % 4, x % 4] * 0.9:
                    px[x, y] = col

def rect(img, box, col):
    ImageDraw.Draw(img).rectangle(box, fill=col)

def scanlines(img, col, every=2, alpha_rows=True):
    """CRT tarama çizgisi: her n. satırı bir ton koyulaştır."""
    arr = np.array(img).astype(np.int16)
    arr[::every] = (arr[::every] * 0.78).astype(np.int16)
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))

def vignette(img, strength=0.55):
    arr = np.array(img).astype(np.float32)
    H, W = arr.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 1.414
    # vignette'i de dither'la ki yumuşak gradyan oluşmasın
    th = BAYER4[yy % 4, xx % 4]
    mask = (d ** 2 * strength * 1.6) > th + 0.25
    arr[mask] *= 0.55
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))

def quantize_to(img, p):
    """Son güvenlik: tüm pikselleri paletteki en yakın renge (ve onların karartılmış hallerine) oturt."""
    cols = [v for k, v in p.items() if k != "name"]
    cols += [tuple(int(c * 0.78) for c in v) for v in cols]
    cols += [tuple(int(c * 0.55) for c in v) for v in cols]
    cols = np.array(cols, dtype=np.int32)
    arr = np.array(img.convert("RGB")).astype(np.int32)
    d = ((arr[:, :, None, :] - cols[None, None]) ** 2).sum(-1)
    return Image.fromarray(cols[d.argmin(-1)].astype(np.uint8))

def upscale(img, k):
    return img.resize((img.width * k, img.height * k), Image.NEAREST)

def crt_finish(big, k):
    """Büyütülmüş karede her pixel satırının son alt satırını hafif koyulaştır: ince CRT hissi."""
    arr = np.array(big).astype(np.float32)
    arr[k - 1::k] *= 0.82
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))

def pixel_wipe(a, b, k, block=6):
    """a'dan b'ye bloklu dither geçişi (k: 0->1)."""
    W, H = a.size
    yy, xx = np.mgrid[0:H, 0:W]
    mask = BAYER4[(yy // block) % 4, (xx // block) % 4] < k
    out = np.where(mask[..., None], np.array(b), np.array(a))
    return Image.fromarray(out.astype(np.uint8))

def ease_out(t):
    return 1 - (1 - t) ** 3

def ease_in_out(t):
    return 3 * t * t - 2 * t * t * t
