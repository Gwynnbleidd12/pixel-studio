"""Yeni video şablonu (stil v2). Kopyala: videos/NNN_isim/video.py, sonra sahneleri yaz.

Bu şablon 4 sn'lik örnek bir sahne çizer: yazı kutusu girer, kelimeler belirir, rozet ve
fps sayacı sırayla gelir, sonra hepsi çıkar. Kurallar:
  style.use("v2")              yeni görünüm (yuvarlak paneller, hap etiketler, dither giriş/çıkış)
  safe_zone.use_layout("v2")   bant düzeni
  safe_zone.set_accent(...)    'ekranda tek amber vurgu' kuralı ölçülsün
  render her zaman --strict-safe ile (taşma, çakışma, >3 öğe, ızgara dışı, çok amber = hata)
Ekrandaki yazı Türkçe ve basit; her ekranda tek fikir, en fazla ~8 kelime.

Kullanım:
  python videos/_template/video.py --preview          # birkaç kare + _safe kopyaları
  python videos/_template/video.py --strict-safe      # sessiz MP4
  python tools/safe_check.py videos/_template/video.py --strict-safe
"""
import sys, subprocess
from pathlib import Path
# Proje kökünü Python'un modül arama listesine ekle ki "engine" paketi bulunabilsin.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from engine.props import *
from engine import ui_v2, easing, safe_zone, style
from engine.style import STYLE_V2 as S
from engine.tiles.rampart import draw_rampart
from engine.sprites.chibi_mascot import draw_chibi

style.use("v2")
safe_zone.use_layout("v2")
p = pal("blood_coal")
safe_zone.set_accent(p["accent"])

VIDEO_ID = Path(__file__).resolve().parent.name
W, H, K, FPS = 270, 480, 4, 30
TOTAL = 4 * FPS
GROUND = 360
TEXTBOX = (17, 94, 239, 128)             # rozetin 4 px altında; gölgesiyle 240 ve 130da biter
EV = {"box": 6, "words": 14, "badge": 2, "fps": 2 + S["stagger"], "out": TOTAL - 12}


def scene(f):
    img = Image.new("RGB", (W, H), p["bg0"])
    dither_gradient(img, (0, 0, W, H), p["bg0"], p["bg1"])
    stars(img, p, seed=2, n=120)
    draw_rampart(img, p, GROUND)
    draw_chibi(img, p, 60, GROUND - 24, "idle", f // 8)
    return img


def frame(f):
    img = scene(f)
    out = f - EV["out"]
    ui_v2.appear(img, lambda l: ui_v2.hud_badge_v2(l, p, "GERÇEK HIZ"), f - EV["badge"], out, name="hud_badge")

    def box(layer):
        inner = ui_v2.textbox_v2(layer, p, TEXTBOX)
        ui_v2.draw_words(layer, p, (inner[0] + 8, inner[1] + 4), "Tek bir kareyi açalım.".split(),
                         f - EV["words"], step=6)
    ui_v2.appear(img, box, f - EV["box"], out, name="yazı kutusu")
    ui_v2.appear(img, lambda l: ui_v2.fps_counter_v2(l, p, 60), f - EV["fps"], out, name="fps_counter")
    return img


def tracked_frame(f):
    safe_zone.begin_frame(f)
    try:
        return frame(f)
    finally:
        safe_zone.end_frame()


def preview():
    safe_zone.reset()
    for f in (10, 40, TOTAL - 8):
        im = tracked_frame(f)
        upscale(im, 2).save(output_path(f"{VIDEO_ID}/prev_f{f:04d}.png"))
        upscale(safe_zone.overlay(im), 2).save(output_path(f"{VIDEO_ID}/prev_f{f:04d}_safe.png"))
    safe_zone.check(strict="--strict-safe" in sys.argv)


def render_video():
    out = output_path(f"{VIDEO_ID}/{VIDEO_ID}.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W * K}x{H * K}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", out]
    safe_zone.reset()
    frames = [tracked_frame(f) for f in range(TOTAL)]
    safe_zone.check(strict="--strict-safe" in sys.argv)   # hata varsa dosya yazılmadan durur
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for im in frames:
        pr.stdin.write(crt_finish(upscale(im, K), K).tobytes())
    pr.stdin.close(); pr.wait()
    print(out)


if __name__ == "__main__":
    if "--none" in sys.argv:
        pass
    elif "--preview" in sys.argv:
        preview()
    else:
        render_video()
