"""Video 003 kontrol sayfaları (yarış objeleri).

  output/character_sheets/003_race_sheet.png   sprite'lar 8x: kartlar, sandık, eşyalar, omuz silkme,
                                               belge + mühür, bitiş çizgisi
  output/hud/003_props.png                     yarış sahnesi, minimap (gerginlik 0 / 0.5 / 1),
                                               big_title (4 kare + silinme), choice_panels
  output/audio_demo/003_sfx.wav                yeni sesler sırayla (konsolda liste)
Kullanım: python tools/race_sheet.py [sprites|props|sfx]
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.props import *
from engine import race, ui_v2
from engine.sprites.karts import kart_frames, draw_kart
from engine.sprites.chest import chest_frames
from engine.sprites.item_icons import item_frames
from engine.sprites.chibi_mascot import chibi_frames, draw_chibi
from engine.sprites.patent_doc import draw_patent_doc, draw_stamp, DOC_W, DOC_H
from engine.sprites.finish_line import draw_finish_line
from engine.audio import *

p = pal("blood_coal")
BG = (14, 14, 16)
INK = (230, 225, 215)


def cell(sprite, label, z=8, pad=2, bg=None):
    w, h = sprite.size
    tile = Image.new("RGB", (w + 2 * pad, h + 2 * pad), bg or p["night"])
    tile.paste(sprite, (pad, pad), sprite if sprite.mode == "RGBA" else None)
    big = upscale(tile, z)
    card = Image.new("RGB", (max(big.width, text_width(label, "title", 16) + 4), big.height + 24), BG)
    card.paste(big, (0, 0))
    draw_text(card, (0, big.height + 2), label, INK, "title", 16)
    return card


def stack(cards, gap=16, horizontal=True):
    if horizontal:
        out = Image.new("RGB", (sum(c.width for c in cards) + gap * (len(cards) - 1), max(c.height for c in cards)), BG)
        x = 0
        for c in cards:
            out.paste(c, (x, 0)); x += c.width + gap
    else:
        out = Image.new("RGB", (max(c.width for c in cards), sum(c.height for c in cards) + gap * (len(cards) - 1)), BG)
        y = 0
        for c in cards:
            out.paste(c, (0, y)); y += c.height + gap
    return out


def sprites():
    rows = []
    for kind, name in (("coffin", "tabut kart"), ("bat", "yarasa kart"), ("ghost", "hayalet kart")):
        rows.append(stack([cell(f, f"{name} {i + 1}") for i, f in enumerate(kart_frames(p, kind))]))
    ch = chest_frames(p)
    it = item_frames(p)
    ci = chibi_frames(p)
    rows.append(stack([cell(f, ["kapalı", "açılış 1", "açılış 2", "açılış 3"][i]) for i, f in enumerate(ch)]
                      + [cell(it["pebble"][0], "çakıl"), cell(it["rocket"][0], "roket 1"),
                         cell(it["rocket"][1], "roket 2")]))
    rows.append(stack([cell(ci["idle"][0], "idle (ref)"), cell(ci["shrug"][0], "omuz silkme 1"),
                       cell(ci["shrug"][1], "omuz silkme 2")]))
    doc = Image.new("RGB", (DOC_W + 30, DOC_H + 20), p["night"])
    draw_patent_doc(doc, p, 4, 4)
    docs = doc.copy()
    draw_stamp(docs, p, 4 + DOC_W // 2, 4 + DOC_H // 2 + 6, 10)
    land = doc.copy()
    draw_stamp(land, p, 4 + DOC_W // 2, 4 + DOC_H // 2 + 6, 4)
    fl = [Image.new("RGB", (40, 64), p["bg1"]) for _ in range(2)]
    for i, im in enumerate(fl):
        draw_finish_line(im, p, 8, 30, 60, f=i * 8 + 4)
    rows.append(stack([cell(doc, "belge", z=4), cell(land, "mühür vuruşu", z=4), cell(docs, "mühürlü", z=4),
                       cell(fl[0], "bitiş (bayrak A)", z=4), cell(fl[1], "bitiş (bayrak B)", z=4)]))
    out = stack(rows, gap=28, horizontal=False)
    path = output_path("character_sheets/003_race_sheet.png")
    out.save(path)
    print(path)


# ---------------------------------------------------------------- props
def mid_canvas(h=150):
    img = Image.new("RGB", (270, h), p["bg0"])
    dither_gradient(img, (0, 0, 270, h), p["bg0"], p["bg1"])
    return img


def labeled(img, label, z=2):
    big = upscale(img, z)
    card = Image.new("RGB", (big.width, big.height + 26), BG)
    card.paste(big, (0, 0))
    draw_text(card, (4, big.height + 4), label, INK, "title", 16)
    return card


def props():
    rows = []
    scenes = []
    for sp in (0.0, 0.6, 1.0):
        img = mid_canvas(96)
        info = race.race_scene(img, p, (0, 0, 269, 95), scroll=40, f=12, speed=sp)
        draw_finish_line(img, p, 200, info["road_top"] + 2, info["road_bottom"] - 1, f=4)
        draw_kart(img, p, "bat", 40, info["lanes"][0] - 31, 1)
        draw_kart(img, p, "coffin", 110, info["lanes"][1] - 31, 2)
        draw_kart(img, p, "ghost", 20, info["lanes"][1] - 31, 0)
        scenes.append(labeled(img, f"race_scene hız {sp:g}"))
    rows.append(stack(scenes))
    maps = []
    for t in (0.0, 0.5, 1.0):
        img = mid_canvas(50)
        racers = [{"pos": 0.15, "kind": "bat", "label": "HEDEF: 1"}, {"pos": 0.15 + 0.55 * t + 0.15, "kind": "player"},
                  {"pos": 0.08, "kind": "ghost"}]
        race.minimap(img, p, (17, 2, 240, 47), racers, {"a": 1, "b": 0, "tension": t}, f=3)
        maps.append(labeled(img, f"minimap gerginlik {t:g}"))
    rows.append(stack(maps))
    titles = []
    L = race.title_len(["RUBBER", "BAND"])
    for age in (2, 7, 13, L + 6):
        img = mid_canvas(146)
        race.big_title(img, p, ["RUBBER", "BAND"], age, area=(17, 0, 240, 145))
        titles.append(labeled(img, f"big_title kare {age}"))
    rows.append(stack(titles))
    erases = []
    for ea in (4, 11, race.ERASE_FRAMES + 6, race.ERASE_FRAMES + 20):
        img = mid_canvas(146)
        race.big_title(img, p, ["RUBBER", "BAND"], 60, area=(17, 0, 240, 145), erase_age=ea, then=["???"])
        erases.append(labeled(img, f"silinme kare {ea}"))
    rows.append(stack(erases))
    img = mid_canvas(146)
    boxes = race.choice_panels(img, p, "ADİL", "HİLE", rect=(17, 30, 239, 100))
    draw_chibi(img, p, 127, 112, "shrug", 1)
    rows.append(labeled(img, "choice_panels + omuz silkme"))
    out = stack(rows, gap=20, horizontal=False)
    path = output_path("hud/003_props.png")
    out.save(path)
    print(path)


# ---------------------------------------------------------------- sfx
SFX = [
    ("engine_loop rölanti -> gaz", lambda: sfx.engine_loop((1.0, 2.2), 2.4)),
    ("engine_loop gaz -> rölanti", lambda: sfx.engine_loop((2.2, 0.9), 1.6)),
    ("whoosh_pass", sfx.whoosh_pass), ("whistle", sfx.whistle), ("stretch_creak", sfx.stretch_creak),
    ("boing", sfx.boing), ("stamp", sfx.stamp), ("chest_open", sfx.chest_open), ("eraser", sfx.eraser),
    ("rubber_twang", sfx.rubber_twang), ("rubber_twang_reverse", sfx.rubber_twang_reverse),
]


def sounds():
    gap = sec(0.5)
    cues, frame = [], gap
    for name, make in SFX:
        snd = make()
        cues.append(cue(frame, name, sound=snd))
        print(f"{frame / FPS:5.1f} sn  {name}")
        frame += -(-len(snd) // SPF) + gap
    tl = Cues(cues).to_timeline(AudioTimeline())
    path = output_path("audio_demo/003_sfx.wav")
    write_wav(path, tl.render(frame)["mix"])
    print(path)


if __name__ == "__main__":
    what = sys.argv[1:] or ["sprites", "props", "sfx"]
    if "sprites" in what:
        sprites()
    if "props" in what:
        props()
    if "sfx" in what:
        sounds()
