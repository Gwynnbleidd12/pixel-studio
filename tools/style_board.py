"""Stil v2 karşılaştırma dosyaları (onay için).

  python tools/style_board.py            # ikisini de üretir
  python tools/style_board.py panels     # output/styleboards/panels.png
  python tools/style_board.py motion     # output/styleboards/motion_demo.mp4 (16 sn, sessiz)

panels.png: aynı yazı kutusu dört şekilde (keskin, r=2, r=3, r=4; hepsi yumuşak gölgeli),
            eski çipler vs hap etiketler, eski düşünce balonu vs yuvarlak kuyruklu balon.
motion_demo.mp4: aynı mini sahne 8 sn ESKİ (v1), 8 sn YENİ (v2). Sırayla: yazı kutusu girişi,
            iki öğenin sırayla girişi, odak karartma, budget_bar dolması, X2 flaşı,
            sahne geçişi, yazı kutusu çıkışı. Altta o an neye bakılacağı yazar.
"""
import sys, subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.props import *
from engine import ui_v2, easing, safe_zone
from engine.style import STYLE_V2 as S
from engine.sprites.chibi_mascot import draw_chibi
from engine.sprites.bat import draw_bat
from engine.tiles.rampart import draw_rampart

p = pal("blood_coal")
K = 4
TEXT = "Tek bir kareyi açalım."


def night(size, seed=3, top="bg0", bottom="bg1"):
    img = Image.new("RGB", size, p[top])
    dither_gradient(img, (0, 0, size[0], size[1]), p[top], p[bottom])
    stars(img, p, seed=seed, n=size[0] * size[1] // 900)
    return img


# ---------------------------------------------------------------- panels.png
def panels():
    W, H = 540, 560
    img = night((W, H), top="bg1", bottom="bg2")   # gölge seçilsin diye biraz açık gece
    lab = lambda xy, s: draw_text(img, xy, s, p["moon"], "body", 16)
    draw_text(img, (14, 8), "YAZI KUTUSU: KÖŞE", p["light"], "title", 16)
    for i, (r, name) in enumerate(((0, "keskin"), (2, "r = 2"), (3, "r = 3"), (4, "r = 4"))):
        x, y = 14 + (i % 2) * 262, 34 + (i // 2) * 78
        lab((x, y), name)
        inner = ui_v2.textbox_v2(img, p, (x, y + 20, x + 240, y + 66), radius=r)
        draw_text(img, (inner[0] + 8, inner[1] + 6), TEXT, p["light"], "title", 16)

    y = 200
    draw_text(img, (14, y), "ETİKETLER", p["light"], "title", 16)
    lab((14, y + 24), "eski (v1)"); lab((276, y + 24), "hap (v2)")
    hud_badge(img, p, "GERÇEK HIZ", "play", xy=(14, y + 46))
    ui_v2.hud_badge_v2(img, p, "GERÇEK HIZ", "play", xy=(276, y + 46))
    chapter_tag(img, p, 1, "TEK KARE", xy=(14, y + 78))
    ui_v2.chapter_tag_v2(img, p, 1, "TEK KARE", xy=(276, y + 78))
    fps_counter(img, p, 60, xy=(14, y + 112))
    fps_counter(img, p, 15, xy=(90, y + 112))
    ui_v2.fps_counter_v2(img, p, 60, xy=(276, y + 112))
    ui_v2.fps_counter_v2(img, p, 15, xy=(356, y + 112))

    y = 350
    draw_text(img, (14, y), "DÜŞÜNCE BALONU", p["light"], "title", 16)
    lab((14, y + 24), "eski (v1)"); lab((276, y + 24), "yuvarlak kuyruk (v2)")
    for x0, fn in ((14, None), (276, ui_v2.thought_bubble_v2)):
        draw_chibi(img, p, x0 + 150, y + 150, "idle", 0)
        head = (x0 + 158, y + 150)
        if fn:
            fn(img, p, "Bu kare nasıl çizildi?", head, (x0 + 10, y + 64), max_w=120)
        else:
            thought_bubble(img, p, "Bu kare nasıl çizildi?", head, (x0 + 12, y + 66), max_w=120)

    big = upscale(img, K)
    out = output_path("styleboards/panels.png")
    big.save(out)
    print(out)


# ---------------------------------------------------------------- motion_demo.mp4
W, H, FPS = 270, 480, 30
HALF = 8 * FPS
GROUND = 360
TB = (17, 72, 240, 118)                    # yazı kutusu (TOP_BAND)
EV = {  # olay kareleri (her yarıda aynı)
    "box_in": 8, "words": 16, "items": 50, "focus": (88, 132), "callout_out": 138,
    "bar": (146, 182), "bar_out": 196, "flash": 172, "wipe": 206, "box_out": 226,
}
NOTES = [(0, "yazı kutusu girişi"), (50, "iki öğe sırayla"), (88, "odak karartma"),
         (146, "budget_bar dolması"), (172, "X2 flaşı"), (206, "sahne geçişi"), (226, "yazı kutusu çıkışı")]


def bat_xy(f):
    return 176 + int(round(10 * math.sin(f / 14))), 236 + int(round(5 * math.sin(f / 7)))


def scene_a(f):
    img = night((W, H), seed=5)
    moon(img, p, 214, 160, 14)
    draw_rampart(img, p, GROUND)
    draw_chibi(img, p, 60, GROUND - 24, "idle", f // 8)
    bx, by = bat_xy(f)
    draw_bat(img, p, bx, by, f)
    return img


def scene_b(f, v2):
    img = night((W, H), seed=9)
    skyline(img, p, GROUND - 16, seed=4)
    k = (f - EV["wipe"]) / 34
    scroll = easing.tween(f, EV["wipe"], EV["wipe"] + 34, 0, 40, "ease_in_out") if v2 else int(40 * easing.clamp01(k))
    draw_rampart(img, p, GROUND, scroll=scroll)
    draw_chibi(img, p, 120, GROUND - 24, "run", f // 4)
    return img


def background(f, v2):
    a0, n = EV["wipe"], (S["crossfade_frames"] if v2 else 8)
    if f < a0:
        return scene_a(f)
    if f >= a0 + n:
        return scene_b(f, v2)
    k = (f - a0 + 1) / n
    return ui_v2.dither_crossfade(scene_a(f), scene_b(f, v2), k) if v2 else pixel_wipe(scene_a(f), scene_b(f, v2), k)


def bar_ms(f, v2):
    a, b = EV["bar"]
    if v2:
        return easing.tween(f, a, b, 0.0, 24.0, "ease_in_out", ipx=False)
    return 24.0 * easing.progress(f, a, b)


def textbox_v1(img, f):
    if not EV["box_in"] <= f < EV["box_out"]:
        return
    inner = y2k_window(img, p, TB)
    words = TEXT.split()
    x = inner[0] + 8
    for i, w in enumerate(words):
        if f >= EV["words"] + i * 6:
            draw_text(img, (x, inner[1] + 6), w, p["light"], "title", 16)
        x += text_width(w, "title", 16) + 5


def frame_v1(f):
    img = background(f, False)
    textbox_v1(img, f)
    bx, by = bat_xy(f)
    if EV["items"] <= f < EV["callout_out"]:
        callout_label(img, p, "YARASA", (bx + 8, by + 5), (40, 176))
    if f >= EV["items"]:
        fps_counter(img, p, 60)
    if EV["bar"][0] <= f < EV["bar_out"]:
        budget_bar(img, p, [(bar_ms(f, False), "moon")], tag=None)
    if 0 <= f - EV["flash"] < 12:
        x2_flash(img, p, (f - EV["flash"]) / 12, (135, 250))
    return img


def frame_v2(f):
    img = background(f, True)
    bx, by = bat_xy(f)
    k = ui_v2.focus_k(f, *EV["focus"])
    if k:
        ui_v2.focus_dim(img, p, (bx - 3, by - 3, bx + 19, by + 13), k)
    st = S["stagger"]

    def box(layer):
        inner = ui_v2.textbox_v2(layer, p, TB)
        ui_v2.draw_words(layer, p, (inner[0] + 8, inner[1] + 6), TEXT.split(), f - EV["words"], step=6)
    ui_v2.appear(img, box, f - EV["box_in"], f - EV["box_out"])
    ui_v2.appear(img, lambda l: ui_v2.callout_label_v2(l, p, "YARASA", (bx + 8, by + 5), (40, 176)),
                 f - EV["items"], f - EV["callout_out"])
    ui_v2.appear(img, lambda l: ui_v2.fps_counter_v2(l, p, 60), f - EV["items"] - st, f - EV["box_out"] - st)
    ui_v2.appear(img, lambda l: budget_bar(l, p, [(bar_ms(f, True), "moon")], tag=None),
                 f - EV["bar"][0], f - EV["bar_out"])
    ui_v2.x2_flash_v2(img, p, f - EV["flash"], (135, 250), hold=14)
    return img


def demo_frame(i):
    v2 = i >= HALF
    f = i - HALF if v2 else i
    img = frame_v2(f) if v2 else frame_v1(f)
    head = "YENİ (v2)" if v2 else "ESKİ (v1)"
    draw_text(img, (17, 26), head, p["accent"] if v2 else p["light"], "title", 32, outline=p["bg0"])
    note = [n for s, n in NOTES if f >= s][-1]
    ImageDraw.Draw(img).rectangle((0, 448, W, H), fill=p["bg0"])
    draw_text(img, (10, 454), note, p["moon"], "body", 16)
    return img


def motion():
    safe_zone.use_layout("v2")
    out = output_path("styleboards/motion_demo.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W * K}x{H * K}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(2 * HALF):
        pr.stdin.write(crt_finish(upscale(demo_frame(i), K), K).tobytes())
    pr.stdin.close(); pr.wait()
    for f in (12, 56, 110, 175, 211):     # kontrol kareleri
        for v2 in (0, 1):
            upscale(demo_frame(f + v2 * HALF), 2).save(output_path(f"styleboards/motion_frames/{'v2' if v2 else 'v1'}_{f:03d}.png"))
    print(out)


if __name__ == "__main__":
    what = sys.argv[1:] or ["panels", "motion"]
    if "panels" in what:
        panels()
    if "motion" in what:
        motion()
