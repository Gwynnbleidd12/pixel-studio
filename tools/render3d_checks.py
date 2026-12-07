"""render3d kontrol görselleri → output/render3d_checks/. Video render etmez.

    python tools/render3d_checks.py

Her görsel önce 270x480 tuvalde çizilir, sonra videodaki gibi x4 büyütülür (1080x1920).
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.pixelkit import pal, upscale, output_path, draw_text, BAYER4  # noqa: E402
from engine.render3d.shading import RAMPS, ramp_pick, draw_shaded_mesh  # noqa: E402
from engine.render3d.math3d import Camera, rotate_x, rotate_y, compose  # noqa: E402
from engine.render3d.mesh import make_cube, draw_wireframe  # noqa: E402
from engine.render3d.raster import RenderTarget, draw_mesh  # noqa: E402

W, H, K = 270, 480, 4


def check_01_wireframe_cube(p):
    """Gece göğü üstünde biraz döndürülmüş tel kafes küp, güvenli kutunun ortasında."""
    img = Image.new("RGB", (W, H), p["night"])
    cam = Camera(eye=(0, 0, -6), focal=140, center=(128, 190))
    model = compose(rotate_x(0.45), rotate_y(0.6))
    draw_wireframe(img, p, make_cube(2), model, cam, "moon")
    return img


def check_02_solid_cube(p):
    """Aynı küp ve kamera, her yüz farklı düz palet rengiyle (z-buffer + arka yüz eleme)."""
    img = Image.new("RGB", (W, H), p["night"])
    cam = Camera(eye=(0, 0, -6), focal=140, center=(128, 190))
    model = compose(rotate_x(0.45), rotate_y(0.6))
    cube = make_cube(2)
    # sıra: ön, arka, sol, sağ, alt, üst
    roles = cube.roles_per_polygon(["main2", "main", "main_dk", "moon", "brown", "light"])
    rt = RenderTarget(W, H)
    draw_mesh(rt, p, cube, model, cam, roles)
    return rt.composite(img)


def check_03_ramps(p):
    """Her rampa için bir satır: ad, renk blokları, 0→1 dither şeridi ve o rampayla ışıklı küp."""
    img = Image.new("RGB", (W, H), p["bg1"])
    px = img.load()
    for row, (name, ramp) in enumerate(RAMPS.items()):
        y0 = 12 + row * 156
        draw_text(img, (8, y0), name, p["light"], size=16)
        for i, role in enumerate(ramp):                       # renk blokları, koyudan parlağa
            for y in range(y0 + 24, y0 + 40):
                for x in range(8 + i * 28, 8 + i * 28 + 24):
                    px[x, y] = p[role]
        for x in range(8, 148):                               # 0 → 1 şerit, rampa + dither
            lo, hi, t = ramp_pick((x - 8) / 139, ramp)
            for y in range(y0 + 48, y0 + 66):
                px[x, y] = p[hi] if t > BAYER4[y % 4, x % 4] else p[lo]
        rt = RenderTarget(W, H)
        cam = Camera(eye=(0, 0, -6), focal=95, center=(206, y0 + 74))
        draw_shaded_mesh(rt, p, make_cube(2), compose(rotate_x(-0.5), rotate_y(0.7)), cam, ramp)
        rt.composite(img)
    return img


def main():
    p = pal("blood_coal")
    checks = {"01_wireframe_cube.png": check_01_wireframe_cube,
              "02_solid_cube.png": check_02_solid_cube,
              "03_ramps.png": check_03_ramps}
    for name, fn in checks.items():
        path = output_path(f"render3d_checks/{name}")
        upscale(fn(p), K).save(path)
        print(path)


if __name__ == "__main__":
    main()
