"""ui_v2: stil v2'nin çizim parçaları (yumuşak hareket + göze rahat tasarım).

Bu dosyadaki hiçbir şey eski (v1) fonksiyonların yerine kendiliğinden geçmez; sadece
açıkça çağrılınca çizer. Ayarlar engine/style.py -> STYLE_V2.

Paneller
  rounded_panel   basamaklı pikselle yuvarlatılmış köşe, köşeyi izleyen 1 px kenarlık,
                  dither'lı yumuşak gölge (palet içi; bulanıklık yok)
  textbox_v2      yuvarlak köşeli Y2K yazı kutusu (krom başlık çubuğu + 3 düğme)
  pill_chip       iki ucu yuvarlak hap; hud_badge_v2, chapter_tag_v2, fps_counter_v2 bunu kullanır
  thought_bubble_v2, callout_label_v2, vector_arrow_v2 (küt uçlu ok)
Hareket
  appear          bir öğeyi 4 adımlı Bayer dither + yukarıdan ease_out inişle getirir/götürür
  draw_words      kelime kelime yazı, her kelime 2-3 karede dither ile belirir
  dither_crossfade  sahne geçişi (piksel piksel Bayer), pixel_wipe'ın yumuşak kardeşi
  focus_dim       odak dışını dither ile bir ton karartır
  x2_flash_v2     yumuşak flaş: en fazla 2 parlak kare, tam ekran beyaz yok, ease_out sönme
"""
import math
import numpy as np
from PIL import Image, ImageDraw
from .pixelkit import BAYER4, draw_text, text_width, wrap, dither_gradient, v2_space
from .props import HUD_H, _icon, _dashed, _x2_two
from . import easing, safe_zone
from .style import STYLE_V2 as S
from .safe_zone import tracked

# ---------------------------------------------------------------- ŞEKİL
# Köşe profili: her satırda köşeden kaç piksel kesilir (üstten aşağı). Elle seçilmiş;
# daire formülü küçük yarıçaplarda ya hiç kesmez ya da pah (45°) gibi durur.
_CORNERS = {0: [], 1: [1], 2: [2, 1], 3: [3, 1, 1], 4: [4, 2, 1, 1]}


def _corner_profile(r):
    if r in _CORNERS:
        return _CORNERS[r]
    # büyük yarıçap (hap uçları): çeyrek daire
    return [r - int(math.sqrt(max(0.0, r * r - (r - i - 0.5) ** 2)) + 0.5) for i in range(r)]


def shape_mask(w, h, r):
    """w x h kutunun yuvarlak köşeli maskesi (True = şeklin içi)."""
    m = np.ones((h, w), bool)
    prof = _corner_profile(min(r, h // 2, w // 2))
    for i, cut in enumerate(prof):
        if cut <= 0:
            continue
        for row in (i, h - 1 - i):
            m[row, :cut] = False
            m[row, w - cut:] = False
    return m


def _edge(mask):
    """Maskenin kenar pikselleri: 4 komşusundan biri dışarıda (ya da tuval kenarı)."""
    pad = np.pad(mask, 1, constant_values=False)
    inner = pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    return mask & ~inner


def _paint(img, x0, y0, mask, col):
    """Maskeyi (x0, y0)'a renkle boyar (tuval dışı kırpılır)."""
    arr = np.array(img)
    H, W = arr.shape[:2]
    h, w = mask.shape
    ax0, ay0 = max(0, x0), max(0, y0)
    ax1, ay1 = min(W, x0 + w), min(H, y0 + h)
    if ax1 <= ax0 or ay1 <= ay0:
        return
    sub = mask[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0]
    arr[ay0:ay1, ax0:ax1][sub] = col
    img.paste(Image.fromarray(arr))


def _soft_shadow(img, p, x0, y0, mask, offset=None, role=None, density=None):
    """Şeklin sağ altına dither'lı gölge: kaydırılmış maske eksi şeklin kendisi; piksellerin
    'density' kadarı (Bayer eşiğiyle) gölge rengine boyanır. Sert tek renk değil."""
    dx, dy = offset or S["shadow_offset"]
    h, w = mask.shape
    big = np.zeros((h + dy, w + dx), bool)
    big[dy:, dx:] = mask
    big[:h, :w] &= ~mask
    yy, xx = np.mgrid[0:h + dy, 0:w + dx]
    big &= BAYER4[(yy + y0) % 4, (xx + x0) % 4] < (density if density is not None else S["shadow_density"])
    _paint(img, x0, y0, big, p[role or S["shadow_role"]])


def rounded_panel(img, p, rect, radius=None, fill_role=None, border_role=None, shadow=None):
    """Yuvarlak köşeli panel. rect = (x0, y0, x1, y1) sınırlar dahil. radius: 2, 3 ya da 4.
    Kenarlık köşeyi basamak basamak izler. İç kutuyu (kenarlığın içi) döndürür."""
    x0, y0, x1, y1 = rect
    w, h = x1 - x0 + 1, y1 - y0 + 1
    r = S["panel_radius"] if radius is None else radius
    m = shape_mask(w, h, r)
    if S["shadow"] if shadow is None else shadow:
        _soft_shadow(img, p, x0, y0, m)
    _paint(img, x0, y0, m, p[fill_role or S["panel_fill"]])
    _paint(img, x0, y0, _edge(m), p[border_role or S["panel_border"]])
    return (x0 + 1, y0 + 1, x1 - 1, y1 - 1)


@tracked("yazı kutusu")
def textbox_v2(img, p, rect, radius=None, bar_h=9):
    """Yuvarlak köşeli Y2K yazı kutusu: panel + krom başlık çubuğu (köşeye göre kırpılır)
    + sağda 3 küçük düğme. Yazının başlayacağı iç kutuyu döndürür."""
    x0, y0, x1, y1 = rect
    r = S["panel_radius"] if radius is None else radius
    rounded_panel(img, p, rect, r)
    w, h = x1 - x0 + 1, y1 - y0 + 1
    inner = shape_mask(w, h, r) & ~_edge(shape_mask(w, h, r))
    bar = img.copy()
    dither_gradient(bar, (x0 + 1, y0 + 1, x1, y0 + bar_h), p["fang"], p["moon"])
    a, b = np.array(img), np.array(bar)
    sub = inner[1:bar_h, :]
    region = (slice(y0 + 1, y0 + bar_h), slice(x0, x1 + 1))
    a[region][sub] = b[region][sub]
    img.paste(Image.fromarray(a))
    d = ImageDraw.Draw(img)
    d.line((x0 + 1, y0 + bar_h, x1 - 1, y0 + bar_h), fill=p["bg0"])
    for i, role in enumerate(("main2", "accent", "moon")):
        bx = x1 - 9 - i * 7
        d.rectangle((bx, y0 + 2, bx + 4, y0 + bar_h - 2), fill=p[role], outline=p["bg0"])
    return (x0 + 1, y0 + bar_h + 1, x1 - 1, y1 - 1)


def pill_chip(img, p, x, y, text, fg="light", bg="bg0", border="mid", pad=4, lead=0, kind="title",
              h=HUD_H):
    """İki ucu yuvarlak hap etiketi. _chip ile aynı yazı yerleşimi; uçlar için yanlara
    birkaç piksel daha pay. Kutuyu döndürür."""
    end = 3
    w = text_width(text, kind, 16) + 2 * (pad + end) + lead
    m = shape_mask(w, h, h // 2)
    if S["shadow"]:
        _soft_shadow(img, p, x, y, m, offset=(1, 1))
    _paint(img, x, y, m, p[bg])
    _paint(img, x, y, _edge(m), p[border])
    draw_text(img, (x + pad + end + lead, y + 1), text, p[fg], kind, 16)
    return (x, y, x + w - 1, y + h - 1)


@tracked("hud_badge")
def hud_badge_v2(img, p, text, icon="play", xy=(17, 68)):
    x, y = xy
    probe = Image.new("RGB", (16, 16))
    lead = _icon(probe, p, icon, 0, 0) + 4 if icon else 0
    box = pill_chip(img, p, x, y, text, "light", "bg0", "main", pad=5, lead=lead)
    if icon:
        _icon(img, p, icon, x + 8, y + 6)
    return box


@tracked("chapter_tag")
def chapter_tag_v2(img, p, number, text, xy=(17, 288)):   # 288: BOTTOM_BAND içinde 8 px ızgarada
    """Hap içinde iki bölüm: solda bordo zeminde numara, sağda bölüm adı."""
    x, y = xy
    num = f"{number:02d}" if isinstance(number, int) else str(number)
    nw = text_width(num, "title", 16) + 12
    tw = text_width(text, "title", 16) + 14
    w, h = nw + tw, HUD_H
    m = shape_mask(w, h, h // 2)
    if S["shadow"]:
        _soft_shadow(img, p, x, y, m, offset=(1, 1))
    _paint(img, x, y, m, p["bg0"])
    left = m.copy(); left[:, nw:] = False
    _paint(img, x, y, left & ~_edge(m), p["main"])
    _paint(img, x, y, _edge(m), p["mid"])
    draw_text(img, (x + 7, y + 1), num, p["light"], "title", 16)
    draw_text(img, (x + nw + 5, y + 1), text, p["light"], "title", 16)
    return (x, y, x + w - 1, y + h - 1)


@tracked("fps_counter")
def fps_counter_v2(img, p, value, xy=None, warn=30):
    text = f"{int(round(value))} FPS"
    w = text_width(text, "title", 16) + 2 * (4 + 3)
    x, y = xy or (safe_zone.SAFE[2] - w, safe_zone.SAFE[3] - HUD_H)   # gölge dahil 240 ve 312'de biter
    low = value < warn
    return pill_chip(img, p, x, y, text, "main2" if low else "accent", "bg0", "main2" if low else "mid")


@tracked("thought_bubble")
def thought_bubble_v2(img, p, text, anchor, box_xy, max_w=120, radius=4):
    """Yuvarlak köşeli balon + kafaya inen yuvarlak kuyruk (3 daire, en küçüğü 2 px)."""
    lines = wrap(text, max_w, "body", 16)
    tw = max(text_width(l, "body", 16) for l in lines)
    w, h = tw + 14, len(lines) * 14 + 9
    bx, by = box_xy
    ax, ay = anchor
    d = ImageDraw.Draw(img)
    ink, fill = p["bg0"], p["light"]
    for k, r in ((0.3, 3), (0.6, 2), (0.88, 2)):      # yuvarlak kuyruk
        cx = int(bx + w // 2 + (ax - bx - w // 2) * k)
        cy = int(by + h + (ay - by - h) * k)
        d.ellipse((cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1), fill=ink)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)
    rounded_panel(img, p, (bx, by, bx + w - 1, by + h - 1), radius, "light", "bg0")
    for i, l in enumerate(lines):
        draw_text(img, (bx + (w - text_width(l, "body", 16)) // 2, by + 3 + i * 14), l, ink, "body", 16)
    return (bx, by, bx + w - 1, by + h - 1)


@tracked("callout_label")
def callout_label_v2(img, p, text, target_xy, box_xy, role="accent"):
    """Yuvarlak köşeli etiket + hedefe kesikli çizgi, ucunda dolu yuvarlak nokta."""
    tx, ty = target_xy
    bx, by = box_xy
    w = text_width(text, "title", 16) + 10
    cx = bx + w if tx > bx + w else (bx if tx < bx else tx)
    cy = by + HUD_H if ty > by + HUD_H else (by if ty < by else by + HUD_H // 2)
    _dashed(img, (cx, cy), (tx, ty), p[role], 2, 1)
    d = ImageDraw.Draw(img)
    d.ellipse((tx - 2, ty - 2, tx + 2, ty + 2), fill=p[role], outline=p["bg0"])
    rounded_panel(img, p, (bx, by, bx + w - 1, by + HUD_H - 1), 3, "bg0", role)
    draw_text(img, (bx + 5, by + 1), text, p["light"], "title", 16)
    return (bx, by, bx + w - 1, by + HUD_H - 1)


@tracked("vector_arrow")
def vector_arrow_v2(img, p, start, vec, label=None, role="accent"):
    """Küt uçlu fizik oku: ucun sivri pikseli yerine 1 px düz uç (2 piksel genişlik)."""
    d = ImageDraw.Draw(img)
    x0, y0 = start
    x1, y1 = x0 + vec[0], y0 + vec[1]
    L = math.hypot(*vec) or 1
    ux, uy = vec[0] / L, vec[1] / L
    nx, ny = -uy, ux
    hx, hy = x1 - ux * 6, y1 - uy * 6
    head = [(x1 + nx * 0.6, y1 + ny * 0.6), (hx + nx * 5, hy + ny * 5),
            (hx - nx * 5, hy - ny * 5), (x1 - nx * 0.6, y1 - ny * 0.6)]
    d.line((x0, y0, hx, hy), fill=p["bg0"], width=4)
    d.polygon([(x + ux, y + uy) for x, y in head], fill=p["bg0"])
    d.line((x0, y0, hx, hy), fill=p[role], width=2)
    d.polygon(head, fill=p[role])
    if label:
        lw = text_width(label, "title", 16) + 14
        lx = x1 + (6 if ux >= 0 else -lw - 6)
        ly = y1 - HUD_H // 2 + (8 if uy > 0.5 else (-8 if uy < -0.5 else 0))
        pill_chip(img, p, int(lx), int(ly), label, "light", "bg0", role, pad=4)


# ---------------------------------------------------------------- HAREKET
def _bayer(h, w, x0=0, y0=0):
    yy, xx = np.mgrid[0:h, 0:w]
    return BAYER4[(yy + y0) % 4, (xx + x0) % 4]


def visibility(age, exit_age=None, enter=None, leave=None, offset=None):
    """Giriş/çıkışta (görünürlük, dikey kayma). Görünürlük 4 adımlı: 0, .25, .5, .75, 1.
    age: girişin başından beri kare (<0: daha gelmedi). exit_age: çıkışın başından beri kare."""
    enter = enter or S["enter_frames"]
    leave = leave or S["exit_frames"]
    off = S["enter_offset"] if offset is None else offset
    if age < 0:
        return 0.0, 0
    if exit_age is not None and exit_age >= 0:
        if exit_age >= leave:
            return 0.0, 0
        t = (exit_age + 1) / leave
        return 1 - math.ceil(t * 4) / 4, -int(round(off * easing.ease_in(t)))
    t = min(1.0, (age + 1) / enter)
    k = math.ceil(t * 4) / 4
    dy = -int(round(off * (1 - easing.ease_out(age / max(1, enter - 1)))))
    return k, dy


def appear(img, draw, age, exit_age=None, enter=None, leave=None, offset=None, name="öğe"):
    """draw(layer) ile çizilen öğeyi giriş/çıkış animasyonuyla img'ye koyar.
    Öğe önce ayrı bir kopyaya çizilir; değişen pikselleri (öğenin kendisi) dikeyde kaydırılır
    ve Bayer eşiğine göre bir kısmı gösterilir: 4 adımda belirir, ease_out ile yerine oturur.
    Güvenli alan kaydı: öğe, içindeki parçalardan bağımsız tek kayıt ('name') olur ve
    yerine oturmuş konumuyla ölçülür (giriş kayması ölçüme girmez).
    Döndürür: draw'ın dönüş değeri."""
    k, dy = visibility(age, exit_age, enter, leave, offset)
    if k <= 0:
        return None
    base = np.array(img)
    layer = img.copy()
    with safe_zone.quiet():
        out = draw(layer)
    safe_zone.report_diff(name, base, np.array(layer))
    if k >= 1 and dy == 0:
        img.paste(layer)
        return out
    L = np.array(layer)
    m = np.any(L != base, axis=-1)
    if dy:
        L = np.roll(L, dy, axis=0); m = np.roll(m, dy, axis=0)
        if dy < 0:
            m[dy:] = False
        else:
            m[:dy] = False
    H, W = m.shape
    vis = m & (_bayer(H, W) < k)
    base[vis] = L[vis]
    img.paste(Image.fromarray(base))
    return out


def draw_words(img, p, xy, words, age, step=8, frames=None, colors=None, size=16, kind="title"):
    """Kelime kelime yazı: i. kelime i*step karesinde başlar, 'frames' karede dither ile belirir.
    colors: kelime başına renk (yoksa hepsi light). Bir satır; satırları çağıran kod böler."""
    frames = frames or S["word_frames"]
    x, y = xy
    before = np.array(img)
    with safe_zone.quiet():
        x = _words(img, p, x, y, words, age, step, frames, colors, size, kind)
    safe_zone.report_diff("yazı", before, np.array(img))
    return x


def _words(img, p, x, y, words, age, step, frames, colors, size, kind):
    for i, w in enumerate(words):
        a = age - i * step
        if a < 0:
            break
        col = (colors or {}).get(i, p["light"])
        k = min(1.0, math.ceil(min(1.0, (a + 1) / frames) * 4) / 4)
        if k >= 1:
            draw_text(img, (x, y), w, col, kind, size)
        else:
            base = np.array(img)
            lay = img.copy()
            draw_text(lay, (x, y), w, col, kind, size)
            L = np.array(lay)
            m = np.any(L != base, axis=-1) & (_bayer(*base.shape[:2]) < k)
            base[m] = L[m]
            img.paste(Image.fromarray(base))
        x += text_width(w, kind, size) + v2_space(size)   # 16: 6 px, 32: 12 px
    return x


def dither_crossfade(a, b, k):
    """a'dan b'ye piksel piksel Bayer geçişi (k: 0->1). pixel_wipe 6 px bloklarla geçer;
    bu 1 px ile geçer, göze yumuşak bir 'erime' gibi gelir. Sadece iki resmin renkleri
    kullanılır, ara renk üretmez (palet korunur)."""
    A, B = np.array(a), np.array(b)
    H, W = A.shape[:2]
    m = _bayer(H, W) < easing.clamp01(k)
    A[m] = B[m]
    return Image.fromarray(A)


def focus_dim(img, p, keep, k=1.0, amount=None):
    """Odak karartma: keep (dikdörtgen ya da dikdörtgen listesi) dışındaki piksellerin
    k*amount kadarı (Bayer eşiğiyle) bg0 olur. k: giriş/çıkış ilerlemesi (0-1)."""
    amount = S["focus_dim"] if amount is None else amount
    if k <= 0:
        return img
    arr = np.array(img)
    H, W = arr.shape[:2]
    dim = _bayer(H, W) < amount * easing.clamp01(k)
    rects = [keep] if keep and isinstance(keep[0], (int, np.integer)) else (keep or [])
    for x0, y0, x1, y1 in rects:
        dim[max(0, y0):y1 + 1, max(0, x0):x1 + 1] = False
    arr[dim] = p["bg0"]
    img.paste(Image.fromarray(arr))
    return img


def focus_k(frame, start, end, frames=None):
    """Odak karartmanın o karedeki gücü: start'ta 'frames' karede gelir, end'de gider."""
    n = frames or S["focus_frames"]
    if frame < start or frame >= end + n:
        return 0.0
    if frame < start + n:
        return easing.ease_out((frame - start + 1) / n)
    if frame >= end:
        return 1 - easing.ease_in((frame - end + 1) / n)
    return 1.0


def x2_flash_v2(img, p, age, center, hold=20):
    """Yumuşak X2 flaşı. age: flaşın başından beri kare.
    0-1. kare: merkezde sınırlı (r=46) seyrek dither parlama; tam ekran beyaz yok.
    Işınlar 'flash_fade_frames' karede ease_out ile uzayıp seyrelerek söner.
    'X2' yazısı dither ile girer, 'hold' kare durur, 4 karede dither ile çıkar."""
    if age < 0:
        return
    cx, cy = center
    bright = S["flash_bright_frames"]
    fade = S["flash_fade_frames"]
    if age < bright:
        dens = 0.35 if age == 0 else 0.18
        arr = np.array(img)
        H, W = arr.shape[:2]
        yy, xx = np.mgrid[0:H, 0:W]
        rr = np.hypot(xx - cx, yy - cy) / 46.0
        m = (rr < 1) & (_bayer(H, W) < dens * (1 - rr))
        arr[m] = p["glow"]
        img.paste(Image.fromarray(arr))
    if age < bright + fade:
        t = (age + 1) / (bright + fade)
        e = easing.ease_out(t)
        lay = img.copy()
        d = ImageDraw.Draw(lay)
        for i in range(8):
            a = i * math.pi / 4 + math.pi / 8
            r0, r1 = 24 + 10 * e, 30 + 26 * e
            d.line((cx + math.cos(a) * r0, cy + math.sin(a) * r0, cx + math.cos(a) * r1, cy + math.sin(a) * r1),
                   fill=p["accent"] if i % 2 else p["glow"], width=1)
        base, L = np.array(img), np.array(lay)
        H, W = base.shape[:2]
        m = np.any(L != base, axis=-1) & (_bayer(H, W) < 1 - e * 0.75)
        base[m] = L[m]
        img.paste(Image.fromarray(base))

    def text(layer):
        xw = text_width("X", "title", 32)
        x, y = cx - (xw + 18) // 2, cy - 19
        draw_text(layer, (x, y), "X", p["accent"], "title", 32, outline=p["bg0"], shadow=p["main"])
        d2 = ImageDraw.Draw(layer)
        mx, my = x + xw + 3, y + 9
        for ox, oy, col in [(dx, dy, p["bg0"]) for dx in (-1, 0, 1) for dy in (-1, 0, 1)] + \
                           [(1, 2, p["main"]), (0, 0, p["accent"])]:
            d2.bitmap((mx + ox, my + oy), _x2_two(), fill=col)
    appear(img, text, age, exit_age=(age - hold) if age >= hold else None, offset=2, name="X2")
