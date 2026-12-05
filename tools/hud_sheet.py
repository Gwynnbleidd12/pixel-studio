"""HUD objelerinin kontrol sayfası: üç dikey tuval (270x480) yan yana, 2x büyütülmüş.
Çıktı: output/hud/hud_sheet.png
Kullanım: python tools/hud_sheet.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.props import *

W, H, K = 270, 480, 2
p = pal("blood_coal")


def backdrop():
    img = Image.new("RGB", (W, H), p["bg1"])
    dither_gradient(img, (0, 0, W, 300), p["night"], p["bg1"])
    stars(img, p, seed=4, n=50, area=(0, 0, W, 240), t=0.3)
    castle(img, p, 380, [(0, W, 14, "wall"), (30, 40, 60, "wall"), (190, 22, 90, "spire")])
    rect(img, (0, 380, W, H), p["bg0"])
    return img


def panel_a():
    """Oyun anı: rozet, bölüm, FPS, çarpışma kutusu, oklar, tuşlar, etiket."""
    img = backdrop()
    hud_badge(img, p, "GERÇEK HIZ", "play")
    hud_badge(img, p, "720 KAT YAVAŞ", "pause", xy=(6, 32))
    # sahte 'oyuncu' kutusu
    rect(img, (120, 300, 135, 323), p["main"])
    hitbox_outline(img, p, (117, 297, 138, 326), blink=True)
    hitbox_outline(img, p, (180, 330, 201, 359), blink=False)
    vector_arrow(img, p, (128, 296), (50, -40), "HIZ")
    vector_arrow(img, p, (128, 326), (0, 40), "YERÇEKİMİ", role="main2")
    callout_label(img, p, "ÇARPIŞMA KUTUSU", (117, 300), box_xy=(10, 230))
    key_icon(img, p, 150, 395, "←")
    key_icon(img, p, 172, 395, "→", pressed=True)
    key_icon(img, p, 196, 395, "Z")
    key_icon(img, p, 150, 422, "SPACE")
    chapter_tag(img, p, 1, "ZIPLAMA")
    fps_counter(img, p, 60, xy=(W - 70, 6))
    return img


def panel_b():
    """Süre bütçesi ve tamponlar."""
    img = backdrop()
    hud_badge(img, p, "BİR KARENİN ÖMRÜ", None)
    budget_bar(img, p, [(4, "moon", "girdi"), (6, "accent", "fizik"), (5, "brown", "çizim")],
               xy=(16, 80), tag="temsili")
    budget_bar(img, p, [(4, "moon"), (9, "accent"), (8, "brown")], xy=(16, 140), tag=None)
    buffer_frame(img, p, (20, 230, 120, 330), "ÖN TAMPON")
    buffer_frame(img, p, (150, 230, 250, 330), "ARKA TAMPON")
    chapter_tag(img, p, 2, "ÇİFT TAMPON")
    fps_counter(img, p, 24)
    return img


def panel_c():
    """Düşünce balonu ve X2 flaşının iki anı."""
    img = backdrop()
    rect(img, (40, 330, 56, 360), p["main"])  # düşünen 'kafa' yerine kutu
    thought_bubble(img, p, "BU KARE NEDEN GECİKTİ?", (48, 328))
    top = img.copy()
    x2_flash(img, p, 0.05, center=(W // 2, 150))
    x2_flash(top, p, 0.4, center=(W // 2, 150))
    x2_flash(top, p, 0.8, center=(W // 2, 230))  # dağılma anı
    # üst yarı t=0.05, alt kısımda t=0.4 ve 0.8 aynı tuvalde karşılaştırma için
    img.paste(top.crop((0, 190, W, 300)), (0, 190))
    return img


if __name__ == "__main__":
    panels = [crt_finish(upscale(fn(), K), K) for fn in (panel_a, panel_b, panel_c)]
    sheet = Image.new("RGB", (len(panels) * (W * K + 16) + 16, H * K + 32), (14, 14, 16))
    for i, pn in enumerate(panels):
        sheet.paste(pn, (16 + i * (W * K + 16), 16))
    out = output_path("hud/hud_sheet.png")
    sheet.save(out)
    print(out)
