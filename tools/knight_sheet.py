"""Vampir şövalye kontrol sayfası (video 004, ONAY 3b ve 3c).

Çıktı: output/character_sheets/004_knight_sheet.png (varsa _2, _3 ... eki alır; --replace ile yenilenir)
Kullanım: python tools/knight_sheet.py

Bölümler:
  1. Şövalye idle (1x ve 4x), nefes ve göz kırpma kareleri; yanında chibi (aynı ölçekte).
  2. İki el kılıcı, 4 yön (1x ve 4x).
  3. Elinde: duruşta kılıç sırtta, kabza sağ elde.
  4. Saldırı: hazırlık, savurma, takip (iki elle kılıç), 1x ve 4x.
  5. Oyun sahnesinde gerçek boyut: 270x480 tuval, sur + gece göğü + yarasa; güvenli alan
     kutusu ve bant sınırları çizili. Oyun ölçeği 2x (öneri) ve 3x (004'ün şimdiki ölçeği).
Sahnede hitbox çizgisi yok (hitbox_outline yalnızca videonun TİTREME bölümünde).
"""
import sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.props import *
from engine import safe_zone as sz
from engine.sprites.knight_mascot import knight_frames, draw_knight_idle_sword, draw_knight_attack, W as KW, H as KH
from engine.sprites.greatsword import greatsword_frames
from engine.sprites.chibi_mascot import chibi_frames
from engine.sprites.bat import bat_frames
from engine.tiles.rampart import draw_rampart

p = pal("blood_coal")
BG = (14, 14, 16)
LABEL = (230, 225, 215)
DIM = (140, 135, 130)
POSES = ("right", "up", "down_right", "up_right")


def cell(sprite, label, z=4, pad=2, bg=None):
    """Sprite'ı gece göğü zeminli kutuda z kat büyütür, altına etiket yazar."""
    w, h = sprite.size
    tile = Image.new("RGB", (w + 2 * pad, h + 2 * pad), bg or p["night"])
    tile.paste(sprite, (pad, pad), sprite if sprite.mode == "RGBA" else None)
    big = upscale(tile, z) if z > 1 else tile
    card = Image.new("RGB", (max(big.width, text_width(label, "title", 16) + 4), big.height + 24), BG)
    card.paste(big, (0, 0))
    draw_text(card, (0, big.height + 2), label, LABEL, "title", 16)
    return card


def stack(cards, gap=16, vertical=False):
    if vertical:
        out = Image.new("RGB", (max(c.width for c in cards), sum(c.height for c in cards) + gap * (len(cards) - 1)), BG)
        y = 0
        for c in cards:
            out.paste(c, (0, y)); y += c.height + gap
        return out
    out = Image.new("RGB", (sum(c.width for c in cards) + gap * (len(cards) - 1), max(c.height for c in cards)), BG)
    x = 0
    for c in cards:
        out.paste(c, (x, out.height - c.height)); x += c.width + gap   # alta hizalı
    return out


def with_sword():
    """Duruş + sırttaki kılıç (kılıç sprite'ın dışına taşar, geniş tuval)."""
    img = Image.new("RGBA", (KW + 24, KH + 12), (0, 0, 0, 0))
    draw_knight_idle_sword(img, p, 20, 10)
    return img


ATTACK_NAMES = ("0 hazırlık", "1 savurma", "2 takip")


def attack_sprite(phase):
    """Saldırı karesi + kılıç; kılıç sprite'ın dışına taşar (geniş tuval, zemin çizgisi y 79)."""
    img = Image.new("RGBA", (KW + 66, KH + 40), (0, 0, 0, 0))
    draw_knight_attack(img, p, 22, 36, phase)
    return img


def game_canvas(g, phase=None, knight=True):
    """270x480 tuval: oyun dünyası g kat büyütülmüş (sur zemini tuvalde y 264, 004'teki gibi).
    Şövalye solda, yarasa sağda; üstüne güvenli alan ve bant çizgileri."""
    gw, gh = 270 // g, 480 // g
    ground = 264 // g
    world = Image.new("RGB", (gw, gh), p["night"])
    stars(world, p, seed=9, n=28, area=(0, 0, gw, ground - 20))
    moon(world, p, int(gw * 0.78), int(gh * 0.2), 8, body="moon", crater="fang", halo="hair_hi")
    draw_rampart(world, p, ground)
    kx = 18 if g == 3 else 34
    ky = ground - KH + 1                       # ayak tabanı (satır 42) zeminin üstünde
    if not knight:
        pass
    elif phase is None:
        draw_knight_idle_sword(world, p, kx, ky)
    else:
        draw_knight_attack(world, p, kx, ky, phase)
    bat = bat_frames(p)["flap"][1]
    world.paste(bat, (kx + KW + 14, ground - 30), bat)
    canvas = upscale(world, g).crop((0, 0, 270, 480))
    return canvas


def overlay(canvas):
    """Güvenli alan (amber) ve bant sınırları (moon, kesikli). Yalnızca kontrol sayfası için."""
    img = canvas.copy()
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = sz.SAFE
    d.rectangle((x0, y0, x1, y1), outline=p["accent"])
    for _, (_, by0, _, by1) in sz.BANDS.items():
        for y in (by0, by1):
            for x in range(x0, x1, 4):
                d.point((x, y), fill=p["moon"])
                d.point((x + 1, y), fill=p["moon"])
    return img


def scene_card(g, label, phase=None):
    c = overlay(game_canvas(g, phase))
    big = upscale(c, 2)
    card = Image.new("RGB", (big.width, big.height + 44), BG)
    card.paste(big, (0, 0))
    draw_text(card, (0, big.height + 2), label, LABEL, "title", 16)
    a = np.array(c) != np.array(overlay(game_canvas(g, phase, knight=False)))
    ys, xs = np.where(a.any(axis=2))
    draw_text(card, (0, big.height + 22), f"şövalye + kılıç: x {xs.min()}-{xs.max()}, y {ys.min()}-{ys.max()}", DIM, "title", 16)
    return card


def main():
    kf = knight_frames(p)
    cf = chibi_frames(p)
    gs = greatsword_frames(p)
    knight = stack([
        cell(kf["idle"][0], "1x", z=1),
        cell(kf["idle"][0], "idle 4x"),
        cell(kf["idle"][1], "nefes 4x"),
        cell(kf["blink"][0], "kırpma 4x"),
        cell(cf["idle"][0], "chibi 4x (eski)"),
    ])
    swords = stack([
        stack([cell(gs[k][0], k, z=1) for k in POSES], gap=8),
        stack([cell(gs[k][0], f"{k} 4x") for k in POSES]),
    ], vertical=True)
    held = stack([cell(with_sword(), "elinde 1x", z=1), cell(with_sword(), "elinde 4x (sırtta)")])
    attacks = stack([stack([cell(attack_sprite(i), n.split()[0], z=1) for i, n in enumerate(ATTACK_NAMES)], gap=8),
                     stack([cell(attack_sprite(i), f"{n} 4x") for i, n in enumerate(ATTACK_NAMES)])], vertical=True)
    scenes = stack([scene_card(2, "duruş, oyun 2x"), scene_card(2, "hazırlık, oyun 2x", 0),
                    scene_card(2, "savurma, oyun 2x", 1), scene_card(2, "takip, oyun 2x", 2)], gap=24)

    sections = [
        ("VAMPİR ŞÖVALYE 22x44 (idle) · chibi ile karşılaştırma", knight),
        ("İKİ EL KILICI · bıçak 38 px, 4 px kalın · 4 yön", swords),
        ("ELİNDE · duruşta kılıç sırtta, kabza sağ elde", held),
        ("SALDIRI · hazırlık, savurma, takip (iki elle kılıç)", attacks),
        ("SAHNEDE GERÇEK BOYUT · oyun 2x · 270x480 tuval (2x gösterim) · amber: güvenli alan, kesikli: bantlar", scenes),
    ]
    rows = []
    for title, body in sections:
        head = Image.new("RGB", (max(body.width, text_width(title, "title", 16) + 4), 26), BG)
        draw_text(head, (0, 4), title, p["accent"], "title", 16)
        rows += [head, body]
    Wd = max(r.width for r in rows) + 32
    Hd = sum(r.height + 12 for r in rows) + 24
    sheet = Image.new("RGB", (Wd, Hd), BG)
    y = 16
    for r in rows:
        sheet.paste(r, (16, y)); y += r.height + 12
    out = Path(output_path("character_sheets/004_knight_sheet.png"))
    n = 2
    while out.exists() and "--replace" not in sys.argv:
        out = out.with_name(f"004_knight_sheet_{n}.png"); n += 1
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main()
