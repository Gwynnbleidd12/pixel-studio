"""Video kapağı: outro karesi (outro_window, maskot smirk) + üstte videonun konusu büyük başlıkla.

Kullanım:
  python tools/cover.py videos/NNN_name/video.py [--tag NAME] [--replace]
Video dosyasından okunanlar:
  COVER_TITLE        (zorunlu) kapak başlığı, ör. "HIT STOP"
  COVER_HI           (isteğe bağlı) başlıkta amber yazılacak tek kelime (en fazla 1 amber)
  cover_background() (isteğe bağlı) 270x480 arka plan; yoksa gece + ay + sur.
                     cover_background(clear) şeklindeyse başlığın mürekkep kutusu (x0, y0, x1, y1)
                     verilir: video o kutunun çevresini (ör. yıldızlardan) temizleyebilir.
  draw_watermark(img)(isteğe bağlı) @Gwynbleiddev filigranı
Çıktılar (üstüne yazılmaz; dosya varsa hata verir, bilerek yenilemek için --replace):
  output/NNN_name/NNN_cover.png      1080x1920 (4x, CRT bitişi)
  output/NNN_name/NNN_cover_4k.png   2160x3840 (8x, CRT bitişi)
  --tag NAME: NNN_cover_NAME.png / NNN_cover_4k_NAME.png (eski kapağın yanına yeni sürüm)

Kurallar: başlık Pixelify 32, light, gerekirse iki satır; güvenli alanın içinde; outro
penceresiyle arasında en az 4 px. Kapakta maskot ile alt yazı arası 8 px (videolarda 10):
başlık yer kapladığı için alt yazı ancak böyle sığıyor. Yine de sığmazsa alt yazı kapakta
gizlenir (ekrana yazılır). Güvenli alan ölçümü --strict-safe gibi çalışır.
"""
import sys, runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PIL import Image
from engine.pixelkit import pal, draw_text, text_width, wrap, upscale, crt_finish, output_path, dither_gradient
from engine.props import stars, moon
from engine import safe_zone, ui_v2
from engine.safe_zone import SAFE
from engine.end_card import outro_window, _wrap_words

W, H = 270, 480
SUBTITLE = "Oyunların perde arkası için takip et."
TITLE_LINE = 34          # 32 punto satır aralığı
GAP = 4                  # başlık ile pencere arası en az
SUB_GAP = 8              # maskot çizgisi ile alt yazı arası (outro_window'da varsayılan 10)


def outro_height(subtitle, max_w):
    n = len(_wrap_words(subtitle.split(), max_w)) if subtitle else 0
    return (9 + 42) + 10 + 112 + SUB_GAP + n * 18


def default_background(p):
    from engine.tiles.rampart import draw_rampart
    img = Image.new("RGB", (W, H), p["bg0"])
    dither_gradient(img, (0, 0, W, H), p["night"], p["bg0"])
    stars(img, p, seed=4, n=90)
    moon(img, p, 206, 170, 24, body="moon", crater="fang", halo="hair_hi")
    draw_rampart(img, p, 330)
    return img


def title_ink_box(lines, y0):
    """Başlık satırlarının mürekkep kutusu (üst/alt): ölçerek, tahminle değil."""
    import numpy as np
    probe = Image.new("RGB", (W, H), (0, 0, 0))
    for i, l in enumerate(lines):
        draw_text(probe, (W // 2, y0 + i * TITLE_LINE), l, (255, 255, 255), "title", 32, center=True)
    rows = np.where(np.array(probe).any(-1).any(-1))[0]
    return rows.min(), rows.max()


def title_ink_rect(lines, y0):
    """Başlığın tam mürekkep kutusu (x0, y0, x1, y1), gölge (+1 sağ/alt) dahil."""
    import numpy as np
    probe = Image.new("RGB", (W, H), (0, 0, 0))
    for i, l in enumerate(lines):
        draw_text(probe, (W // 2, y0 + i * TITLE_LINE), l, (255, 255, 255), "title", 32, center=True)
    a = np.array(probe).any(-1)
    rows, cols = np.where(a.any(1))[0], np.where(a.any(0))[0]
    return int(cols.min()), int(rows.min()), int(cols.max()) + 1, int(rows.max()) + 1


def build(mod):
    p = mod.get("p") or pal("blood_coal")
    title = mod["COVER_TITLE"]
    hi = mod.get("COVER_HI")
    area_w = SAFE[2] - SAFE[0] - 1
    lines = wrap(title, area_w, "title", 32)
    assert len(lines) <= 2, f"başlık iki satıra sığmıyor: {lines}"
    # başlığın mürekkep üstü SAFE[1]'e otursun (glifin üstünde boş satırlar var)
    top, _ = title_ink_box(lines, 0)
    y0 = SAFE[1] - top
    _, bottom = title_ink_box(lines, y0)
    # +1 başlığın gölgesi, +1 pencerenin dış çerçevesi (y2k_window kutunun 1 px dışını boyar)
    area = (SAFE[0] + 1, bottom + 1 + 1 + GAP + 1, SAFE[2] - 1, SAFE[3])
    if "cover_background" in mod:
        import inspect
        bg = mod["cover_background"]
        base = bg(title_ink_rect(lines, y0)) if inspect.signature(bg).parameters else bg()
    else:
        base = default_background(p)
    ui_v2.focus_dim(base, p, (0, 0, 0, 0), 1.0, amount=0.6)       # outro'daki gibi sahne geri çekilir
    notes = []
    # Önce alt yazıyla dene; güvenli alan kontrolünden geçmezse alt yazısız çiz.
    # (Alanı aşağı uzatmak işe yaramıyor: ortalama pencereyi de iter, alt yazının konturu
    # güvenli alanın 1 px dışına taşar.)
    for subtitle in (SUBTITLE, ""):
        try:
            img = draw_cover(mod, p, base, lines, y0, hi, subtitle, area)
            break
        except RuntimeError as e:
            notes.append(f"alt yazı gizlendi: alt yazıyla güvenli alan kontrolü geçmedi ({e})")
    safe_zone.check(strict=True)
    return img, notes


def draw_cover(mod, p, base, lines, y0, hi, subtitle, area):
    """Kapağı çizer ve güvenli alanı sessizce ölçer; ihlal varsa RuntimeError."""
    safe_zone.reset()
    safe_zone.begin_frame(0)
    img = outro_window("Gwynbleiddev", subtitle, "smirk", p=p, size=(W, H), hi=("takip et.",), base=base,
                       area=area, gap=SUB_GAP)
    for i, l in enumerate(lines):
        if hi and hi in l.split():
            x = W // 2 - text_width(l, "title", 32) // 2
            for wd in l.split():
                col = p["accent"] if wd == hi else p["light"]
                draw_text(img, (x, y0 + i * TITLE_LINE), wd, col, "title", 32, shadow=p["main"])
                x += text_width(wd + " ", "title", 32)
        else:
            draw_text(img, (W // 2, y0 + i * TITLE_LINE), l, p["light"], "title", 32, shadow=p["main"], center=True)
    if "draw_watermark" in mod:
        mod["draw_watermark"](img)
    safe_zone.end_frame()
    safe_zone.check(strict=True, quiet=True)
    return img


def main():
    path = Path(sys.argv[1]).resolve()
    old = sys.argv
    sys.argv = [str(path), "--none"]
    try:
        mod = runpy.run_path(str(path), run_name="cover")
    finally:
        sys.argv = old
    vid = path.parent.name
    num = vid.split("_")[0]
    tag = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else ""
    sfx = f"_{tag}" if tag else ""
    outs = [output_path(f"{vid}/{num}_cover{sfx}.png"), output_path(f"{vid}/{num}_cover_4k{sfx}.png")]
    for o in outs:
        if Path(o).exists() and "--replace" not in sys.argv:
            raise SystemExit(f"{o} zaten var; üstüne yazılmaz")
    img, notes = build(mod)
    crt_finish(upscale(img, 4), 4).save(outs[0])
    crt_finish(upscale(img, 8), 8).save(outs[1])
    for n in notes:
        print("NOT:", n)
    for o in outs:
        print(o)


if __name__ == "__main__":
    main()
