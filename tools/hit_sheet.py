"""Video 004 kontrol sayfası: saldırı pozu, kılıç, kıvılcım ve hit stop şeridi.

Çıktı: output/character_sheets/004_hit_sheet.png (varsa _2, _3 ... eki alır; --replace ile yenilenir)
Kullanım: python tools/hit_sheet.py

Şerit (6 kare, ağır vuruş, 8 kare donma): hazırlık, savurma, çarpma (flaş + kıvılcım +
ekran sarsıntısı), donmanın ortası, donmanın sonu (titreme küçülmüş), bırakma (geri itilme).
Kesikli kutular hitbox: titreme sırasında yerinden oynamaz.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.props import *
from engine.sprites.chibi_mascot import chibi_frames, draw_attack
from engine.sprites.bat import bat_frames
from engine.sprites.sword import sword_frames
from engine.sprites.hit_spark import spark_frames, draw_spark
from engine.tiles.rampart import draw_rampart
from engine import hit_stop as hs
from engine import race

p = pal("blood_coal")
Z = 8
BG = (14, 14, 16)


def cell(sprite, label, z=Z, pad=2):
    w, h = sprite.size
    tile = Image.new("RGB", (w + 2 * pad, h + 2 * pad), p["night"])
    tile.paste(sprite, (pad, pad), sprite if sprite.mode == "RGBA" else None)
    big = upscale(tile, z)
    card = Image.new("RGB", (max(big.width, text_width(label, "title", 16) + 4), big.height + 24), BG)
    card.paste(big, (0, 0))
    draw_text(card, (0, big.height + 2), label, (230, 225, 215), "title", 16)
    return card


def row(cards, gap=16):
    w = sum(c.width for c in cards) + gap * (len(cards) - 1)
    out = Image.new("RGB", (w, max(c.height for c in cards)), BG)
    x = 0
    for c in cards:
        out.paste(c, (x, 0)); x += c.width + gap
    return out


def attack_cell(phase):
    img = Image.new("RGBA", (34, 32), (0, 0, 0, 0))
    draw_attack(img, p, 8, 6, phase)
    return img


HIT = hs.HitStop([hs.Hit(0, 8, "heavy")])


def mini(f):
    """96x56 oyun karesi: chibi solda saldırır, yarasa sağda vurulur. f: vuruşa göre kare."""
    img = Image.new("RGB", (96, 56), p["night"])
    stars(img, p, seed=5, n=20)
    draw_rampart(img, p, 44, parapet=False)
    g = HIT.game_frame(f) if f >= 0 else f
    phase = 0 if g < -1 else (1 if g <= 0 else 2)
    draw_attack(img, p, 30, 20, phase)
    bx, by = 52, 22
    if g > 0:
        bx += min(10, 3 * g)                                   # bırakınca geri itilir
    dx, dy = HIT.shake(f)
    bat = bat_frames(p)["flap"][1]
    bat = hs.flash_sprite(bat, p, HIT.flash(f))
    img.paste(bat, (bx + dx, by + dy), bat)
    hitbox_outline(img, p, (bx + 1, by + 2, bx + 14, by + 8), blink=True)   # hitbox: titremez
    a = f
    if 0 <= a < 4:
        draw_spark(img, p, 54, 26, a)
    hs.impact_flash(img, p, (54, 26), HIT.flash(f), radius=14)
    sx, sy = HIT.screen(f)
    race.shake(img, sx, sy)
    return img


def main():
    fr = chibi_frames(p)
    sw = sword_frames(p)
    sections = [
        ("SALDIRI POZU (chibi 16x24 + kılıç)", [cell(fr["idle"][0], "idle")] +
         [cell(attack_cell(i), n) for i, n in enumerate(("0 hazırlık", "1 savurma", "2 takip"))]),
        ("KILIÇ (4 yön)", [cell(sw[k][0], k) for k in ("right", "up", "down_right", "up_right")]),
        ("KIVILCIM (4 kare)", [cell(s, f"{i}") for i, s in enumerate(spark_frames(p))] +
         [cell(s, f"{i} amber") for i, s in enumerate(spark_frames(p, amber=True))]),
        ("HIT STOP ŞERİDİ (ağır: 8 kare donma, 4x)", [cell(mini(f), lab, z=3, pad=0) for f, lab in
                                                     ((-3, "-3 hazırlık"), (-1, "-1 savurma"), (0, "0 çarpma"),
                                                      (3, "3 donma"), (7, "7 son kare"), (11, "11 bırakma"))]),
    ]
    rows = []
    for title, cards in sections:
        r = row(cards)
        head = Image.new("RGB", (r.width, 26), BG)
        draw_text(head, (0, 4), title, p["accent"], "title", 16)
        rows += [head, r]
    W = max(r.width for r in rows) + 32
    H = sum(r.height + 12 for r in rows) + 24
    sheet = Image.new("RGB", (W, H), BG)
    y = 16
    for r in rows:
        sheet.paste(r, (16, y)); y += r.height + 12
    out = Path(output_path("character_sheets/004_hit_sheet.png"))
    n = 2
    while out.exists() and "--replace" not in sys.argv:
        out = out.with_name(f"004_hit_sheet_{n}.png"); n += 1
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main()
