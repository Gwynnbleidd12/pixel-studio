"""15 sn'lik test Short'u: "GTA'nın motoru bir pinpon oyunuyla doğdu".

Akış (saniye):
 0.0-3.2  CRT açılır, "BUNU BİLİYOR MUYDUN?" yazılır  (hook)
 3.2-7.6  Pinpon rallisi + "GTA'NIN MOTORU / BİR PİNPON OYUNUYLA DOĞDU"
 7.6-11.8 Sert vuruş: top yukarı uçar, kamera yukarı kayar, top aya dönüşür, şehir ışıkları yanar
11.8-14.0 Kapanış: maskot + kanal adı + veda
Kullanım: python videos/001_rage_pingpong/video.py [palette] [--preview]
"""
import sys, subprocess
from pathlib import Path
# Proje kökünü Python'un modül arama listesine ekle ki "engine" paketi bulunabilsin.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from engine.props import *
from engine.end_card import end_card
from engine import safe_zone
from engine import style
style.use("v1")   # eski video: görünüm v1'de kalır (kareler birebir aynı)

VIDEO_ID = Path(__file__).resolve().parent.name  # klasör adı çıktı dosyasının adı olur
_args = [a for a in sys.argv[1:] if not a.startswith("--")]  # --preview palet adı sanılmasın
PNAME = _args[0] if _args else "blood_coal"
p = pal(PNAME)
W, H, K, FPS = 270, 480, 4, 30
DUR = 14.0

def caption_words(img, words, t, start, y, per=0.12, kind="title", size=16, hi=None):
    """Shorts tarzı kelime kelime beliren alt yazı. hi: vurgulanacak kelime indexleri."""
    shown = [w for i, w in enumerate(words) if t >= start + i * per]
    if not shown:
        return
    lines = wrap(" ".join(words), W - 24, kind, size)
    # her kelimenin hangi satırda olduğunu bul
    idx, cy = 0, y
    for line in lines:
        lw = line.split()
        x = W // 2 - (sum(text_width(q, kind, size) for q in lw) + (size // 3) * (len(lw) - 1)) // 2
        for w in lw:
            if t >= start + idx * per:
                age = t - (start + idx * per)
                pop = -3 if age < 0.05 else (-1 if age < 0.1 else 0)
                col = p["accent"] if (hi and idx in hi) else p["light"]
                if age < 0.06:
                    col = p["glow"]
                draw_text(img, (x, cy + pop), w, col, kind, size, outline=p["bg0"])
            x += text_width(w, kind, size) + size // 3
            idx += 1
        cy += size + 4

# ---------------------------------------------------------------- SAHNE 1
def scene_hook(t):
    img = Image.new("RGB", (W, H), p["bg0"])
    dither_gradient(img, (0, 300, W, H), p["bg0"], p["bg1"])
    # masa üstü ve monitör
    rect(img, (0, 330, W, H), p["bg1"])
    ImageDraw.Draw(img).line((0, 330, W, 330), fill=p["mid"])
    on = min(1, max(0, (t - 0.2) / 0.8))
    sx0, sy0, sx1, sy1 = crt(img, p, (12, 150, 258, 322), on=on, t=t)
    if on >= 1:
        lines = ["BUNU", "BİLİYOR", "MUYDUN?"]
        full = " ".join(lines)
        n = int((t - 1.05) / 0.06)  # daktilo hızı
        typed = full[:max(0, n)]
        parts, cnt = [], 0
        for ln in lines:
            take = max(0, min(len(ln), len(typed) - cnt))
            parts.append(ln[:take]); cnt += len(ln) + 1
        cy = sy0 + 10
        for i, ln in enumerate(parts):
            col = p["accent"] if i == 2 else p["light"]
            draw_text(img, ((sx0 + sx1) // 2, cy), ln, col, "title", 32,
                      shadow=p["bg0"], center=True)
            cy += 38
        if int(t * 3) % 2 == 0 and len(typed) >= len(full):  # imleç
            rect(img, ((sx0 + sx1) // 2 + 74, cy - 34, (sx0 + sx1) // 2 + 81, cy - 12), p["accent"])
    # ekran yansıması masaya
    if on >= 1:
        dither_circle(img, W // 2, 334, 60, p["bg2"], density=0.6)
    return img

# ---------------------------------------------------------------- SAHNE 2-3 (ortak dünya)
TABLE_Y = 330          # dünya koordinatında masa üstü
L_PAD = (20, 318)
R_PAD = (250, 312)
RALLY = 0.72           # bir vuruşun süresi

def ball_pos(u, left_to_right):
    """Raket -> masada sekme -> diğer raket."""
    a, b = (L_PAD, R_PAD) if left_to_right else (R_PAD, L_PAD)
    ax, ay = a[0] + (12 if left_to_right else -12), a[1] - 8
    bx, by = b[0] + (-12 if left_to_right else 12), b[1] - 8
    bounce_x = ax + (bx - ax) * 0.62
    bounce_y = TABLE_Y + 14
    if u < 0.62:
        k = u / 0.62
        x = ax + (bounce_x - ax) * k
        y = ay + (bounce_y - ay) * k - 34 * 4 * k * (1 - k) * 0.6
    else:
        k = (u - 0.62) / 0.38
        x = bounce_x + (bx - bounce_x) * k
        y = bounce_y + (by - bounce_y) * k - 26 * 4 * k * (1 - k)
    return x, y

def world(t, cam_y, lit, show_table=True):
    """cam_y: kameranın dünya üzerindeki üst kenarı (yukarı pan için azalır)."""
    img = Image.new("RGB", (W, H), p["bg0"])
    # gökyüzü (dünya -300'den başlar)
    dither_gradient(img, (0, 0, W, H), p["bg0"], p["bg1"])
    stars(img, p, seed=3, n=90, area=(0, 0, W, int(H * 0.7)), t=t)
    # şehir: dünyada y=300 tabanlı, kamera ile kayar
    city = Image.new("RGB", (W, 260), p["bg0"])
    dither_gradient(city, (0, 0, W, 260), p["bg0"], p["bg1"])
    stars(city, p, seed=3, n=40, area=(0, 0, W, 120), t=t)
    skyline(city, p, base_y=258, t=t, lit=lit)
    img.paste(city, (0, int(40 - cam_y)))  # şehir dünyada y=40..300
    if show_table:
        # masa bölgesi: koyu zemin
        floor_y = int(300 - cam_y)
        rect(img, (0, floor_y, W, H), p["bg0"])
        dither_gradient(img, (0, floor_y, W, min(H, floor_y + 30)), p["bg1"], p["bg0"])
        lay = Image.new("RGB", (W, 200), p["bg0"])
        lay.paste(img.crop((0, floor_y, W, floor_y + 200)), (0, 0))
        ping_pong_table(lay, p, W // 2, TABLE_Y - 300 + 2, w=210, depth=48, tilt=34)
        img.paste(lay, (0, floor_y))
    return img

def scene_rally(t):  # t: sahne içi zaman
    cam_y = 0
    lit = 0.35
    img = world(t, cam_y, lit)
    n = int(t / RALLY)
    u = (t % RALLY) / RALLY
    ltr = n % 2 == 0
    bx, by = ball_pos(u, ltr)
    # raketler: vuruş anında savrulma
    swing_l = max(0, 1 - (t % (2 * RALLY)) / 0.12) if ltr else 0
    swing_r = max(0, 1 - ((t - RALLY) % (2 * RALLY)) / 0.12) if not ltr else 0
    paddle(img, p, L_PAD[0], L_PAD[1] - cam_y, swing=swing_l, s=2)
    paddle(img, p, R_PAD[0], R_PAD[1] - cam_y, flip=True, swing=swing_r, s=2)
    # top izi
    for j in range(1, 4):
        tx, ty = ball_pos(max(0, u - j * 0.04), ltr)
        img.putpixel((int(tx), int(ty)), p["mid"] if j > 1 else p["brown"])
    ball(img, p, int(bx), int(by), r=3)
    if u > 0.6 and u < 0.66:  # sekme kıvılcımı
        d = ImageDraw.Draw(img)
        sx = int(ball_pos(0.62, ltr)[0])
        for dx in (-4, 4):
            d.point((sx + dx, TABLE_Y + 13), fill=p["glow"])
    caption_words(img, ["GTA'NIN", "MOTORU..."], t, 0.25, 60, per=0.18, hi={0}, size=32)
    caption_words(img, ["BİR", "PİNPON", "OYUNUYLA", "DOĞDU"], t, 1.9, 140, per=0.16, hi={1}, size=32)
    return img, (u < 0.06)

def scene_launch(t):  # 0..4.2
    # 0-0.25: sert vuruş, 0.25-2.6: top yükselir + kamera yukarı kayar, sonra ay olur
    pan = ease_in_out(min(1, max(0, (t - 0.25) / 2.4)))
    shift = int(pan * 170)  # dünyayı aşağı kaydırınca kamera yukarı bakıyormuş gibi olur
    lit = 0.35 + 0.65 * ease_out(min(1, max(0, (t - 1.2) / 1.8)))
    img = world(t + 4.4, -shift, lit)
    paddle(img, p, L_PAD[0], L_PAD[1] + shift, swing=max(0, 1 - t / 0.15), s=2)
    paddle(img, p, R_PAD[0], R_PAD[1] + shift, flip=True, s=2)
    # top: soldaki raketten yukarı-sağa, sonra ayın yerine
    sx, sy = L_PAD[0] + 12, L_PAD[1] - 8 + shift
    mx, my = 196, 92
    k = ease_out(min(1, max(0, (t - 0.05) / 2.6)))
    bx = sx + (mx - sx) * k
    by = sy + (my - sy) * k - 40 * 4 * k * (1 - k)
    r = 3 + (16 - 3) * ease_in_out(min(1, max(0, (t - 1.2) / 1.6)))
    if r > 3:
        moon(img, p, int(bx), int(by), int(r))
    else:
        ball(img, p, int(bx), int(by), r=3)
    caption_words(img, ["2006:", "İLK", "RAGE", "OYUNU"], t, 0.6, 250, per=0.16, hi={2}, size=32)
    caption_words(img, ["SONRA", "GTA", "IV", "GELDİ."], t, 2.3, 330, per=0.16, hi={1, 2}, size=32)
    return img, (t < 0.1)

def scene_end(t):
    return end_card((W, H), p, t)

# ---------------------------------------------------------------- ZAMAN ÇİZELGESİ
def frame(t):
    shake = False
    if t < 3.2:
        img = scene_hook(t)
        if t > 2.95:  # pinpon sahnesine bloklu geçiş
            img = pixel_wipe(img, scene_rally(0)[0], (t - 2.95) / 0.25)
    elif t < 7.6:
        img, shake = scene_rally(t - 3.2)
    elif t < 11.8:
        img, shake = scene_launch(t - 7.6)
        if t > 11.5:
            img = pixel_wipe(img, scene_end(0), (t - 11.5) / 0.3)
    else:
        img = scene_end(t - 11.8)
    img = vignette(img, 0.45)
    if shake:
        img = img.transform(img.size, Image.AFFINE, (1, 0, 1, 0, 1, -1), fillcolor=p["bg0"])
    return img

def render(out=None, preview_times=None):
    out = out or output_path(f"{VIDEO_ID}_{PNAME}.mp4")
    if preview_times:
        for tt in preview_times:
            crt_finish(upscale(frame(tt), K), K).save(
                output_path(f"prev_{VIDEO_ID}_{PNAME}_{tt:05.2f}.png"))
        return
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W*K}x{H*K}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-level", "4.1", "-movflags", "+faststart", out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    safe_zone.reset()
    for i in range(int(DUR * FPS)):
        safe_zone.begin_frame(i)            # yazı/HUD kutularını ölç (pikselleri değiştirmez)
        small = frame(i / FPS)
        safe_zone.end_frame()
        big = crt_finish(upscale(small, K), K)
        pr.stdin.write(big.tobytes())
    pr.stdin.close(); pr.wait()
    safe_zone.check(strict="--strict-safe" in sys.argv)
    print(out)

if __name__ == "__main__":
    if "--preview" in sys.argv:
        render(preview_times=[2.6, 4.0, 6.0, 8.5, 10.6, 13.0])
    else:
        render()
