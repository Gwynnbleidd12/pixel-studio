"""Aynı sahneyi 3 palette çizip yan yana koyar: tarz seçimi için."""
import sys
from pathlib import Path
# Proje kökünü Python'un modül arama listesine ekle ki "engine" paketi bulunabilsin.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.props import *

def panel(pname):
    p = pal(pname)
    W, H = 320, 180
    img = Image.new("RGB", (W, H), p["bg0"])
    dither_gradient(img, (0, 0, W, 110), p["bg0"], p["bg1"])
    stars(img, p, n=50, area=(0, 0, W, 90), t=0.4)
    moon(img, p, 270, 34, 11)
    skyline(img, p, base_y=150, t=0.3, lit=0.9)
    rect(img, (0, 150, W, H), p["bg0"])
    # sol: CRT ve yazı
    sx0, sy0, sx1, sy1 = crt(img, p, (14, 62, 120, 140), on=1.0)
    draw_text(img, ((sx0 + sx1) // 2, sy0 + 6), "RAGE", p["accent"], "title", 16,
              shadow=p["bg0"], center=True)
    draw_text(img, ((sx0 + sx1) // 2, sy0 + 26), "2006", p["light"], "retro", 8, center=True)
    # sağ: pinpon masası
    ping_pong_table(img, p, 215, 118, w=120, depth=26, tilt=20)
    paddle(img, p, 160, 118)
    paddle(img, p, 272, 112, flip=True)
    ball(img, p, 228, 92)
    for i, (bx, by) in enumerate([(180, 104), (195, 96), (212, 92)]):  # top izi
        img.putpixel((bx, by), p["mid"] if i < 2 else p["brown"])
    # alt yazı (caption stili)
    cap = "MOTOR BİR PİNPON OYUNUYLA DOĞDU"
    draw_text(img, (W // 2, 160), cap, p["light"], "title", 16, outline=p["bg0"], center=True)
    img = vignette(img, 0.5)
    return img, p

def build(out=None, k=3):
    out = out or output_path("styleboard.png")
    rows = []
    for name in PALETTES:
        img, p = panel(name)
        big = crt_finish(upscale(img, k), k)
        # etiket + renk şeridi
        strip = Image.new("RGB", (big.width, 40), (14, 14, 16))
        d = ImageDraw.Draw(strip)
        keys = [k_ for k_ in PALETTES[name] if k_ != "name"]
        sw = 34
        for i, key in enumerate(keys):
            d.rectangle((big.width - (len(keys) - i) * sw - 8, 8,
                         big.width - (len(keys) - i - 1) * sw - 10, 32), fill=p[key])
        lab = Image.new("RGB", (160, 14), (14, 14, 16))
        draw_text(lab, (2, -1), p["name"], (235, 235, 235), "title", 16)
        strip.paste(upscale(lab, 2).crop((0, 0, 320, 28)), (10, 6))
        rows += [strip, big]
    Wt = rows[1].width
    Ht = sum(r.height for r in rows) + 10 * len(rows)
    board = Image.new("RGB", (Wt, Ht), (14, 14, 16))
    y = 0
    for r in rows:
        board.paste(r, (0, y)); y += r.height + 5
    board.save(out)
    return out

if __name__ == "__main__":
    print(build())
