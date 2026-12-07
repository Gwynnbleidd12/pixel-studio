"""render3d kontrol görselleri → output/render3d_checks/. Video render etmez.

    python tools/render3d_checks.py

Her görsel önce 270x480 tuvalde çizilir, sonra videodaki gibi x4 büyütülür (1080x1920).
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.pixelkit import pal, upscale, output_path  # noqa: E402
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


def main():
    p = pal("blood_coal")
    checks = {"01_wireframe_cube.png": check_01_wireframe_cube,
              "02_solid_cube.png": check_02_solid_cube}
    for name, fn in checks.items():
        path = output_path(f"render3d_checks/{name}")
        upscale(fn(p), K).save(path)
        print(path)


if __name__ == "__main__":
    main()
