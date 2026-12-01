"""YouTube banner'ı (2560x1440). Önemli her şey ortadaki 1546x423 güvenli alanda.

Çıktı: output/branding/banner.png ve güvenli alanı gösteren banner_safe_area.png
"""
import sys
from pathlib import Path
# Proje kökünü Python'un modül arama listesine ekle ki "engine" paketi bulunabilsin.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.props import *
from engine.mascot import draw_mascot

K = 4                       # 640x360 tuval * 4 = 2560x1440
W, H = 640, 360
SAFE_W, SAFE_H = 1546, 423  # telefonda görünen alan (büyütülmüş piksel)
# Tuvalde güvenli alanın içinde kalan tam pikseller
SX0, SX1 = math.ceil((W * K - SAFE_W) / 2 / K), (W * K + SAFE_W) // 2 // K - 1
SY0, SY1 = math.ceil((H * K - SAFE_H) / 2 / K), (H * K + SAFE_H) // 2 // K - 1
RAIL_Y = SY1 - 3            # korkuluğun üst kenarı

def banner(p):
    """Düzen: maskot tam ortada, pencere hemen üstünde, ay solda, şato sağda."""
    cx = W // 2
    img = Image.new("RGB", (W, H), p["night"])
    dither_gradient(img, (0, 0, W, SY0), p["bg0"], p["night"])
    stars(img, p, seed=21, n=200, area=(0, 0, W, RAIL_Y), t=0.4)
    moon(img, p, SX0 + 37, SY0 + 35, 30, body="moon", crater="fang", halo="hair_hi")
    castle(img, p, RAIL_Y, [
        (0, W, 10, "wall"),                                               # alçak sur
        (SX1 - 77, 77, 32, "wall"), (SX1 - 62, 18, 60, "spire"), (SX1 - 26, 14, 72, "spire"),
        # Güvenli alanın dışı: yalnızca masaüstü ve TV görür
        (SX1, 130, 42, "wall"), (544, 24, 112, "spire"), (586, 16, 84, "spire"), (612, 30, 62, "wall"),
        (0, 50, 54, "wall"), (12, 20, 104, "spire"), (54, 14, 74, "spire"), (78, 44, 28, "wall")])
    draw_mascot(img, p, cx - 24, RAIL_Y - 56, "smirk")
    balustrade(img, p, RAIL_Y, h=52)
    dither_gradient(img, (0, RAIL_Y + 53, W, H), p["bg1"], p["bg0"])
    box = (cx - 120, SY0 + 2, cx + 120, RAIL_Y - 56)
    ix0, iy0, ix1, iy1 = y2k_window(img, p, box, tail=(cx + 24, cx + 13, RAIL_Y - 46))
    # 32'lik yazının görünen kısmı 9. satırda başlar ve 28 satır sürer: kutuya dikeyde ortala
    ty = iy0 + (iy1 - iy0 + 1 - 28) // 2 - 9
    draw_text(img, ((ix0 + ix1) // 2 + 1, ty), "Gwynbleiddev", p["light"], "title", 32,
              shadow=p["main"], center=True)
    return img

def safe_area_check(big):
    """Güvenli alanın dışını karartır ve sınırını çizer: yalnızca kontrol içindir."""
    x0, y0 = (big.width - SAFE_W) // 2, (big.height - SAFE_H) // 2
    box = (x0, y0, x0 + SAFE_W, y0 + SAFE_H)
    out = Image.fromarray((np.array(big) * 0.35).astype(np.uint8))
    out.paste(big.crop(box), box[:2])
    ImageDraw.Draw(out).rectangle(box, outline=(0, 255, 0), width=3)
    return out

if __name__ == "__main__":
    big = upscale(banner(pal("blood_coal")), K)
    for name, im in (("banner.png", big), ("banner_safe_area.png", safe_area_check(big))):
        path = output_path(os.path.join("branding", name))
        im.save(path)
        print(path, im.size, os.path.getsize(path) // 1024, "KB")
