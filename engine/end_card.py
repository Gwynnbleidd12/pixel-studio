"""Her videonun ortak kapanış ekranı: maskot + kanal adı + veda."""
from .props import *
from .mascot import draw_mascot
from . import safe_zone

CHANNEL = "Gwynbleiddev"
FAREWELL = ["Gününüz", "güzel", "geçsin"]
TALK_START, WORD_GAP = 0.75, 0.22  # saniye

def _expression(t):
    talk_end = TALK_START + WORD_GAP * len(FAREWELL) + 0.1
    if TALK_START <= t < talk_end:  # konuşurken ağız açılıp kapanır
        return "talk" if int((t - TALK_START) / 0.1) % 2 == 0 else "idle"
    if 0.45 <= t < 0.57:
        return "blink"
    return "smirk" if t > talk_end + 0.15 else "idle"

def end_card(size, p, t):
    """t: kapanışın içindeki saniye. Animasyon yaklaşık 1.7 sn'de tamamlanır."""
    W, H = size
    cx = W // 2
    img = Image.new("RGB", size, p["bg0"])
    dither_gradient(img, (0, 0, W, H), p["night"], p["bg0"])
    stars(img, p, seed=11, n=70, t=t)
    moon(img, p, cx, 190, 62, body="moon", crater="fang", halo="hair_hi")
    k = ease_out(min(1, t / 0.5))
    draw_mascot(img, p, cx - 48, 190 + int(16 * (1 - k)), _expression(t), scale=2)
    # pelerinin alt kenarı zemine otursun
    rect(img, (0, 302, W, H), p["bg0"])
    lw = int(100 * k)
    rect(img, (cx - lw, 302, cx + lw, 303), p["accent"])
    if t > 0.25:
        draw_text(img, (cx, 316), CHANNEL, p["light"], "title", 32, shadow=p["main"], center=True)
    n = int((t - TALK_START) / WORD_GAP) + 1 if t >= TALK_START else 0
    x = cx - text_width(" ".join(FAREWELL), "title", 16) // 2
    for word in FAREWELL[:n]:
        draw_text(img, (x, 360), word, p["accent"], "title", 16)
        x += text_width(word + " ", "title", 16)
    return img


def _wrap_words(words, max_w, size=16):
    """Kelimeleri max_w pikseli aşmayacak satırlara böler."""
    lines, cur = [], []
    for w in words:
        if cur and text_width(" ".join(cur + [w]), "title", size) > max_w:
            lines.append(cur); cur = []
        cur.append(w)
    return lines + ([cur] if cur else [])


def outro_window(title, subtitle, mascot_expression="smirk", p=None, size=(270, 480), hi=(),
                 top=118, base=None, area=None, gap=10):
    """Yeniden kullanılabilir kapanış: banner'daki Y2K pencere çerçevesi içinde 32 punto
    başlık, pencerenin altında v3 maskot büstü (2x), en altta 16 punto alt yazı.

    mascot_expression: idle / blink / smirk / talk. Animasyonu çağıran kod seçer
      (ör. önce blink, sonra smirk); fonksiyonun kendisi zamandan bağımsız.
    hi: alt yazıda amber yazılacak ifadeler (ör. ("takip et",)).
    base: altına çizilecek arka plan (RGB). Yoksa bg0 dolu tuval.
    area: (x0, y0, x1, y1) verilirse her şey bu kutuya sığdırılır ve dikeyde ortalanır
      (ör. safe_zone.SAFE). None: eski yerleşim (tuval genişliği, 'top').
    gap: maskotun oturduğu çizgi ile alt yazı arası (px). Videolar 10; kapak yer için 8 kullanır.
    Döndürür: yeni RGB resim. Açılış geçişi için çağıran kod pixel_wipe(base, sonuç, k) yapar.
    """
    p = p or pal("blood_coal")
    W, H = size
    img = base.copy() if base is not None else Image.new("RGB", size, p["bg0"])
    before = np.array(img) if safe_zone._frame is not None else None
    safe_zone._depth += 1          # içteki yazı/pencere çağrıları ayrı kayıt olmasın
    try:
        _outro_draw(img, p, title, subtitle, mascot_expression, hi, top, area, W, gap)
    finally:
        safe_zone._depth -= 1
    if before is not None:   # güvenli alan kaydı: pencere + maskot + alt yazının kutusu
        box_, mask_ = safe_zone._diff_box(before, np.array(img))
        if box_ is not None:
            safe_zone.report("outro_window", box_, mask_)
    return img


def _outro_draw(img, p, title, subtitle, mascot_expression, hi, top, area, W, gap=10):
    tw = text_width(title, "title", 32)
    if area is None:
        cx, max_w = W // 2, W - 24
        bw = min(W - 24, max(160, tw + 32))        # kenarlarda en az 12 px boşluk
    else:
        ax0, ay0, ax1, ay1 = area
        cx, max_w = (ax0 + ax1 + 1) // 2, ax1 - ax0 + 1
        bw = min(max_w - 1, max(160, tw + 16))
        n_lines = len(_wrap_words(subtitle.split(), max_w))
        total = (9 + 42) + 10 + 112 + gap + n_lines * 18
        top = ay0 + (ay1 - ay0 + 1 - total) // 2
    box = (cx - bw // 2, top, cx + bw // 2, top + 9 + 42)
    ix0, iy0, ix1, iy1 = y2k_window(img, p, box)
    draw_text(img, (cx, iy0 + 2), title, p["light"], "title", 32, shadow=p["main"], center=True)
    # maskot büstü pencerenin altında
    my = box[3] + 10
    draw_mascot(img, p, cx - 48, my, mascot_expression, scale=2)
    rect(img, (cx - 60, my + 112, cx + 60, my + 112), p["accent"])   # büstün oturduğu çizgi
    # alt yazı, gerekirse iki satır; vurgulu ifadelerin kelimeleri amber
    hot = {w for h in hi for w in h.split()}
    y = my + 112 + gap
    for line in _wrap_words(subtitle.split(), max_w):
        x = cx - text_width(" ".join(line), "title", 16) // 2
        for w in line:
            col = p["accent"] if w.strip(".,!?") in hot or w in hot else p["light"]
            draw_text(img, (x, y), w, col, "title", 16, outline=p["bg0"])
            x += text_width(w + " ", "title", 16)
        y += 18
