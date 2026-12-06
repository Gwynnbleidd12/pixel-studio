"""Video 004 kontrol sayfası: lanetli iki el kılıcı + ghoul + ete vuruş etkisi (ONAY 4).

Çıktı: output/character_sheets/004_weapon_enemy_sheet.png (varsa _2, _3 ... eki alır; --replace ile yenilenir)
Kullanım: python tools/weapon_enemy_sheet.py

Bölümler:
  1. İki el kılıcı 4 yön (1x ve 4x), gece göğü ve bg1 üstünde; şövalyenin elinde.
  2. Ghoul: idle (2), hit (squash), recover (stretch); 1x ve 4x.
  3. hit_impact_ring (4 kare) ve metal parıltısı (3 kare).
  4. Vuruş şeridi (ağır, 8 kare donma): hazırlık, çarpma, donma, son kare, squash, stretch, idle.
  5. Oyun sahnesinde gerçek boyut (oyun 2x): şövalye ve ghoul karşı karşıya; güvenli alan
     ve bantlar çizili. Hitbox çizgisi yok (hitbox_outline yalnızca videonun TİTREME bölümünde).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from engine.props import *
from engine import hit_stop as hs
from engine.sprites.sword import greatsword_frames
from engine.sprites.knight_mascot import draw_knight_idle_sword, draw_knight_attack, H as KH
from engine.sprites.ghoul import ghoul_frames, draw_ghoul, ghoul_pose, FOOT_Y as GFOOT
from engine.sprites.impact_ring import impact_ring_frames, draw_impact_ring
from engine.sprites.hit_spark import glint_frames, draw_glint
from engine.tiles.rampart import draw_rampart
from engine import race
from knight_sheet import cell, stack, overlay, BG, LABEL, DIM, POSES, attack_sprite, with_sword

p = pal("blood_coal")
G = 2                              # oyun ölçeği (tuvale 2x)
GW, GH = 270 // G, 480 // G
GROUND = 264 // G                  # sur zemini (tuvalde y 264)
KX, KY = 34, GROUND - KH + 1       # şövalye sol üst (ayak tabanı zeminde)
GX, GY = 76, GROUND - 1 - GFOOT    # ghoul tuvalinin sol üstü (ayak tabanı zeminde)
CONTACT = (80, KY + 17)            # bıçağın ghoul'a değdiği nokta (savurmada kılıç yüksekliği)
HIT = hs.HitStop([hs.Hit(0, 8, "heavy")])


def world(f=None, knight=True, ghoul=True):
    """Oyun karesi (135x240). f None: karşı karşıya duruş; aksi halde vuruşa göre kare f
    (0 = çarpma; 0-7 donma; 8'den sonra toparlanma)."""
    img = Image.new("RGB", (GW, GH), p["night"])
    stars(img, p, seed=9, n=28, area=(0, 0, GW, GROUND - 20))
    moon(img, p, int(GW * 0.78), int(GH * 0.2), 8, body="moon", crater="fang", halo="hair_hi")
    draw_rampart(img, p, GROUND)
    if f is None:
        if knight:
            draw_knight_idle_sword(img, p, KX, KY)
        if ghoul:
            draw_ghoul(img, p, GX, GY, "idle", 0, facing="left")
        return img
    g = HIT.game_frame(f) if f >= 0 else f
    frozen = HIT.frozen(f)
    phase = 0 if g < -1 else (1 if g <= 0 else 2)
    if ghoul:
        after = f - 8                                     # donma bittikten sonra geçen kare
        pose = "hit" if frozen else ghoul_pose(after) if f >= 0 else "idle"
        gf = ghoul_frames(p, "left")[pose][0]
        gf = hs.flash_sprite(gf, p, HIT.flash(f) * 0.5)   # dither'lı flaş: %50, sonra %25 (iri gövde bembeyaz olmasın)
        dx, dy = HIT.shake(f)                             # titreme: sadece çizim
        img.paste(gf, (GX + dx, GY + dy), gf)
    if knight:
        draw_knight_attack(img, p, KX, KY, phase)
    if 0 <= f < 4:
        draw_impact_ring(img, p, CONTACT[0], CONTACT[1], f)
    if 0 <= f < 3:
        draw_glint(img, p, CONTACT[0] - 3, CONTACT[1] - 2, f)   # bıçağın üst kenarında
    race.shake(img, *HIT.screen(f))
    return img


def canvas(f=None, **kw):
    return upscale(world(f, **kw), G).crop((0, 0, 270, 480))


def scene_card(label, f=None):
    c = overlay(canvas(f))
    big = upscale(c, 2)
    card = Image.new("RGB", (big.width, big.height + 44), BG)
    card.paste(big, (0, 0))
    draw_text(card, (0, big.height + 2), label, LABEL, "title", 16)
    base = np.array(overlay(canvas(f, knight=False, ghoul=False)))
    boxes = []
    for name, kw in (("şövalye", {"ghoul": False}), ("ghoul", {"knight": False})):
        a = np.array(overlay(canvas(f, **kw))) != base
        ys, xs = np.where(a.any(axis=2))
        boxes.append(f"{name} y {ys.min()}-{ys.max()}")
    draw_text(card, (0, big.height + 22), " · ".join(boxes), DIM, "title", 16)
    return card


def strip_cell(f, label):
    """Vuruş şeridi karesi: sahnenin eylem bölgesi, 3x."""
    crop = world(f).crop((22, 60, 122, 136))
    return cell(crop.convert("RGBA"), label, z=3, pad=0)


def main():
    gs = greatsword_frames(p)
    gf = ghoul_frames(p)
    ghoul_cards = [(gf["idle"][0], "idle 1"), (gf["idle"][1], "idle 2 (nefes)"),
                   (gf["hit"][0], "hit (squash)"), (gf["recover"][0], "recover (stretch)")]
    sword = stack([
        stack([cell(gs[k][0], k, z=1) for k in POSES] + [cell(gs["right"][0], "bg1 üstünde", z=1, bg=p["bg1"])], gap=8),
        stack([cell(gs[k][0], f"{k} 4x") for k in POSES]),
        stack([cell(gs["right"][0], "right 4x, bg1 üstünde", bg=p["bg1"]),
               cell(with_sword(), "elinde 4x (sırtta)"), cell(attack_sprite(1), "savurma 4x")]),
    ], vertical=True)
    ghoul = stack([
        stack([cell(f, n.split()[0], z=1) for f, n in ghoul_cards], gap=8),
        stack([cell(f, f"{n} 4x") for f, n in ghoul_cards]),
    ], vertical=True)
    fx = stack([cell(f, f"halka {i} 6x", z=6) for i, f in enumerate(impact_ring_frames(p))] +
               [cell(f, f"parıltı {i} 6x", z=6) for i, f in enumerate(glint_frames(p))])
    strip = stack([strip_cell(f, lab) for f, lab in
                   ((-3, "-3 hazırlık"), (0, "0 çarpma"), (3, "3 donma"), (7, "7 son kare"),
                    (9, "9 squash"), (12, "12 stretch"), (16, "16 idle"))], gap=12)
    scenes = stack([scene_card("karşı karşıya, oyun 2x"), scene_card("çarpma (donma 0)", 0),
                    scene_card("donma 3 (titreme)", 3), scene_card("bırakma: stretch", 12)], gap=24)
    sections = [
        ("LANETLİ İKİ EL KILICI · çelik bıçak, kırmızı damarlar · 4 yön", sword),
        ("GHOUL ~28x36 · idle, hit (squash), recover (stretch)", ghoul),
        ("VURUŞ ETKİSİ · hit_impact_ring (4 kare) + metal parıltısı (3 kare)", fx),
        ("VURUŞ ŞERİDİ · ağır, 8 kare donma · ghoul titrer, sonra squash > stretch > idle (3x)", strip),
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
    out = Path(output_path("character_sheets/004_weapon_enemy_sheet.png"))
    n = 2
    while out.exists() and "--replace" not in sys.argv:
        out = out.with_name(f"004_weapon_enemy_sheet_{n}.png"); n += 1
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main()
