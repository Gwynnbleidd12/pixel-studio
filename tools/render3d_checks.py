"""render3d kontrol görselleri → output/render3d_checks/. Video render etmez.

    python tools/render3d_checks.py

Her görsel önce 270x480 tuvalde çizilir, sonra videodaki gibi x4 büyütülür (1080x1920).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.pixelkit import pal, upscale, output_path, draw_text, BAYER4  # noqa: E402
from engine.render3d.shading import (  # noqa: E402
    RAMPS, ramp_pick, ramp_nearest, draw_shaded_mesh, face_normals, light_values,
)
from engine.render3d.math3d import transform_points  # noqa: E402
from engine.render3d.raster import prepare_mesh  # noqa: E402
from engine.render3d.math3d import rotate_x, rotate_y, compose, translate  # noqa: E402
from engine.render3d.camera import Camera  # noqa: E402
from engine.render3d.outline import apply_outline  # noqa: E402
from engine.render3d.mesh import make_cube, make_plane, make_pyramid, draw_wireframe  # noqa: E402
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


def _shaded_cube(p, size, center, focal, model, ramp, face_dither, bg="bg1"):
    img = Image.new("RGB", size, p[bg])
    rt = RenderTarget(*size)
    cam = Camera(eye=(0, 0, -6), focal=focal, center=center)
    draw_shaded_mesh(rt, p, make_cube(2), model, cam, ramp, face_dither=face_dither)
    return rt.composite(img)


def check_07_face_dither_compare(p):
    """Solda face_dither=True (iki renk arası dither), sağda False (en yakın tek renk).
    Satırlar: blood ve stone rampası. Küp ve ışık 03_ramps ile aynı."""
    img = Image.new("RGB", (W, 330), p["bg1"])
    model = compose(rotate_x(-0.5), rotate_y(0.7))
    draw_text(img, (24, 8), "dither", p["light"], size=16)
    draw_text(img, (172, 8), "düz", p["light"], size=16)
    for row, name in enumerate(("blood", "stone")):
        y0 = 36 + row * 148
        draw_text(img, (8, y0), name, p["moon"], size=16)
        for col, fd in enumerate((True, False)):
            cell = _shaded_cube(p, (130, 120), (65, 64), 95, model, RAMPS[name], fd)
            img.paste(cell, (col * 138 + 4, y0 + 20))
    return img


def _step_jumps(p, ramp, tilt, step=0.25):
    """Küp y ekseninde 0→360° dönerken, görünen bir yüzün en yakın rampa basamağının
    değiştiği açılar (face_dither=False'ta renk burada aniden atlar)."""
    cube = make_cube(2)
    cam = Camera(eye=(0, 0, -6), focal=60, center=(28, 38))
    jumps, prev = [], None
    for a in np.arange(0, 360 + step, step):
        model = compose(rotate_x(tilt), rotate_y(np.radians(a)))
        world = transform_points(model, cube.vertices)
        values = light_values(face_normals(world, cube.faces))
        _, _, idx = prepare_mesh(cube, model, cam)
        now = {int(cube.polygon_of[i]): ramp.index(ramp_nearest(values[i], ramp)) for i in idx}
        if prev is not None and any(now[k] != prev[k] for k in now.keys() & prev.keys()):
            jumps.append(float(a))
        prev = now
    return jumps


def check_08_face_dither_rotation(p):
    """Küp y ekseninde 45° aralıkla 8 kare; üst satır face_dither=True, alt satır False.
    Her satırın altındaki çizgi 0→360°: açık çentik = kare açısı, amber çentik = düz modda
    bir yüzün rengi basamak atlıyor (0,25° adımla hesaplandı)."""
    ramp, tilt = RAMPS["blood"], -0.5
    cw, ch, x0 = 56, 72, 8
    img = Image.new("RGB", (x0 * 2 + cw * 8, 256), p["bg1"])
    jumps = _step_jumps(p, ramp, tilt)
    d = ImageDraw.Draw(img)
    for row, (label, fd) in enumerate((("dither", True), ("düz", False))):
        y0 = 6 + row * 122
        draw_text(img, (x0, y0), label, p["light"], size=16)
        for k in range(8):
            model = compose(rotate_x(tilt), rotate_y(np.radians(k * 45)))
            img.paste(_shaded_cube(p, (cw, ch), (28, 38), 60, model, ramp, fd), (x0 + k * cw, y0 + 20))
            draw_text(img, (x0 + k * cw + 4, y0 + 22), f"{k * 45}", p["mid"], kind="retro", size=8)
        ly = y0 + 20 + ch + 8                               # zaman çizgisi
        d.line([(x0, ly), (x0 + cw * 8 - 1, ly)], fill=p["mid"])
        to_x = lambda a: x0 + int(round(a / 45 * cw)) + cw // 2
        for k in range(8):
            d.line([(to_x(k * 45), ly - 2), (to_x(k * 45), ly + 2)], fill=p["moon"])
        if not fd:
            for a in jumps:
                x = to_x(a) if to_x(a) < x0 + cw * 8 else to_x(a - 360)
                d.line([(x, ly - 4), (x, ly + 4)], fill=p["accent"])
    return img, jumps


def check_04_outline_cube(p):
    """Solda kontur kapalı, sağda açık. Küp (blood) önde, piramit (stone) arkada:
    siluet ve iki objenin değdiği kenar bg0 çizgi alır; yüzler arası kenar almaz."""
    img = Image.new("RGB", (W, 200), p["bg1"])
    draw_text(img, (40, 8), "kapalı", p["light"], size=16)
    draw_text(img, (176, 8), "açık", p["light"], size=16)
    for col, on in enumerate((False, True)):
        rt = RenderTarget(130, 160)
        cam = Camera(eye=(0, 0, -7), focal=80, center=(65, 84))
        draw_shaded_mesh(rt, p, make_pyramid(2.6), compose(translate([1.3, 0.6, 2.5]), rotate_y(0.4)),
                         cam, RAMPS["stone"], object_id=2)
        draw_shaded_mesh(rt, p, make_cube(2), compose(translate([-0.9, -0.6, 0]), rotate_x(-0.5),
                         rotate_y(0.7)), cam, RAMPS["blood"], object_id=1)
        apply_outline(rt, p, enabled=on)
        cell = rt.composite(Image.new("RGB", (130, 160), p["bg1"]))
        img.paste(cell, (col * 138 + 4, 34))
    return img


def check_05_iso_scene(p):
    """İzometrik (ortografik, 2:1) küçük sahne: zemin + 3 küp, kontur açık, snapping açık.
    Tuval 270x480; sahne güvenli kutunun ortasında."""
    img = Image.new("RGB", (W, H), p["night"])
    cam = Camera.isometric(scale=18, center=(128, 196), snap=True)
    rt = RenderTarget(W, H)
    scene = [  # (mesh, model, rampa, object_id)
        (make_plane(6, 6), translate([0, 0, 0]), "stone", 1),
        (make_cube(2), translate([-1.2, 1.0, 0.6]), "blood", 2),
        (make_cube(1.4), translate([1.4, 0.7, -0.8]), "stone", 3),
        (make_cube(0.8), compose(translate([1.4, 1.8, -0.8]), rotate_y(0.5)), "chrome", 4),
    ]
    for mesh, model, ramp, oid in scene:
        draw_shaded_mesh(rt, p, mesh, model, cam, RAMPS[ramp], object_id=oid)
    apply_outline(rt, p)
    return rt.composite(img)


def main():
    p = pal("blood_coal")
    checks = {"01_wireframe_cube.png": check_01_wireframe_cube,
              "02_solid_cube.png": check_02_solid_cube,
              "03_ramps.png": check_03_ramps,
              "07_face_dither_compare.png": check_07_face_dither_compare,
              "04_outline_cube.png": check_04_outline_cube,
              "05_iso_scene.png": check_05_iso_scene,
              "08_face_dither_rotation.png": check_08_face_dither_rotation}
    for name, fn in checks.items():
        out = fn(p)
        if isinstance(out, tuple):                 # 08 ayrıca basamak atlama açılarını döndürür
            out, jumps = out
            print("  basamak atlama açıları:", ", ".join(f"{a:g}°" for a in jumps))
        path = output_path(f"render3d_checks/{name}")
        upscale(out, K).save(path)
        print(path)


if __name__ == "__main__":
    main()
