"""Karakter sayfası: chibi maskot, yarasa ve sur tile'ları 8x büyütülmüş, etiketli.
Ayrıca 4x 'oyun içi' önizleme: videoda gerçekte göreceğin boyut.

Çıktı: output/character_sheets/character_sheet.png, output/character_sheets/in_game_4x.png
Kullanım: python tools/character_sheet.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.props import *
from engine.mascot import sprite as bust_sprite
from engine.sprites.chibi_mascot import chibi_frames
from engine.sprites.bat import bat_frames
from engine.tiles.rampart import rampart_tiles, draw_rampart

p = pal("blood_coal")
Z = 8          # sayfa büyütmesi
BG = (14, 14, 16)


def cell(sprite, label, bg=None, z=Z, pad=1):
    """Bir sprite'ı gece mavisi zeminde, etiketiyle bir kart olarak döndürür."""
    w, h = sprite.size
    tile = Image.new("RGB", (w + 2 * pad, h + 2 * pad), bg or p["night"])
    tile.paste(sprite, (pad, pad), sprite if sprite.mode == "RGBA" else None)
    big = upscale(tile, z)
    card = Image.new("RGB", (max(big.width, text_width(label, "title", 16) + 4), big.height + 24), BG)
    card.paste(big, (0, 0))
    draw_text(card, (0, big.height + 2), label, (230, 225, 215), "title", 16)
    return card


def row(cards, gap=16):
    w = sum(c.width for c in cards) + gap * (len(cards) - 1)
    h = max(c.height for c in cards)
    out = Image.new("RGB", (w, h), BG)
    x = 0
    for c in cards:
        out.paste(c, (x, 0)); x += c.width + gap
    return out


def title(text, w):
    out = Image.new("RGB", (w, 44), BG)
    draw_text(out, (0, 8), text, (224, 168, 78), "title", 32)
    return out


def stack(parts, gap=20):
    w = max(pp.width for pp in parts)
    out = Image.new("RGB", (w + 64, sum(pp.height for pp in parts) + gap * len(parts) + 32), BG)
    y = 32
    for pp in parts:
        out.paste(pp, (32, y)); y += pp.height + gap
    return out


def sheet():
    ch = chibi_frames(p)
    chibi = [cell(f, f"idle {i + 1}") for i, f in enumerate(ch["idle"])]
    chibi += [cell(ch["blink"][0], "blink")]
    run = [cell(f, f"run {i + 1}") for i, f in enumerate(ch["run"])]
    air = [cell(ch[k][0], k) for k in ("jump_up", "jump_apex", "fall", "land")]
    ref = cell(bust_sprite(p, "idle"), "v3 büst (referans)", z=4)
    bats = bat_frames(p)
    bat = [cell(f, f"kanat {i + 1}") for i, f in enumerate(bats["flap"])] + [cell(bats["dive"][0], "dalış")]
    tiles = rampart_tiles(p)
    tl = [cell(img, name, pad=0) for name, img in tiles.items()]
    parts = [title("CHIBI MASKOT  16x24", 900), row(chibi + [ref]), row(run), row(air),
             title("YARASA  16x10", 900), row(bat),
             title("SUR TILE SETİ  16x16", 900), row(tl)]
    return stack(parts)


def in_game():
    """Gerçek video ölçeğinde (270 genişlik, 4x) küçük bir sahne: sur, maskot, yarasalar."""
    W, H = 270, 160
    img = Image.new("RGB", (W, H), p["night"])
    dither_gradient(img, (0, 0, W, 90), p["bg0"], p["night"])
    stars(img, p, seed=8, n=40, area=(0, 0, W, 80), t=0.2)
    moon(img, p, 220, 34, 14, body="moon", crater="fang", halo="night")
    draw_rampart(img, p, ground_y=112)
    ch = chibi_frames(p)
    for x, f in ((30, ch["idle"][0]), (70, ch["run"][1]), (110, ch["jump_apex"][0]), (150, ch["land"][0])):
        img.paste(f, (x, 112 - 23 if f is not ch["jump_apex"][0] else 112 - 23 - 20), f)
    bats = bat_frames(p)
    for x, y, f in ((190, 60, bats["flap"][0]), (215, 72, bats["flap"][2]), (240, 50, bats["dive"][0])):
        img.paste(f, (x, y), f)
    return crt_finish(upscale(img, 4), 4)


if __name__ == "__main__":
    out = output_path("character_sheets/character_sheet.png")
    sheet().save(out)
    out2 = output_path("character_sheets/in_game_4x.png")
    in_game().save(out2)
    print(out); print(out2)
