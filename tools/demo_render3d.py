"""render3d TEST demosu (yayın için değil): 10 sn, 270x480 → x4 1080x1920, 30 fps, H.264 High 4.1.

0-5 sn  perspektif, kamera SABİT: dither'lı gece göğü + ay, ortada blood küp yarım tur döner
        (easing), kontur açık; önde küpün alt köşesine binen maskot.
5-10 sn izometrik kamera: stone zemin + 4 küplük şato bloğu (+ bordo çatı); kamera easing ile
        sağa kayar, snapping açık.
Geçiş: ui_v2.dither_crossfade (4,6-5,4 sn). Tek yazı: "Bu küp gerçek 3D." (güvenli kutuda,
        270x480 tuvalde x 17-240, y 68-312). Ses: step sequencer, 120 BPM, 5 ölçü = 10 sn.

Kullanım:
  python tools/demo_render3d.py --preview   # birkaç kare + _safe kopyaları + ölçüm
  python tools/demo_render3d.py             # output/demo_render3d.mp4 (sesli) + ölçüm
  python tools/demo_render3d.py --gif       # docs/render3d_demo.gif (x2, 540x960)
"""
import sys
import subprocess
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.props import *                                    # noqa: F401,F403 pal, Image, stars, moon...
from engine import ui_v2, safe_zone, style
from engine.easing import tween
from engine.mascot import draw_mascot
from engine.audio import Song, Bar, AudioTimeline, write_wav, mux
from engine.render3d.camera import Camera
from engine.render3d.math3d import compose, translate, rotate_x, rotate_y, transform_points
from engine.render3d.mesh import make_cube, make_plane, make_pyramid
from engine.render3d.raster import prepare_mesh
from engine.render3d.scene3d import Scene3D
from engine.render3d.shading import RAMPS, face_normals, light_values, ramp_nearest

style.use("v2")
safe_zone.use_layout("v2")
p = pal("blood_coal")
safe_zone.set_accent(p["accent"])

ROOT = Path(__file__).resolve().parents[1]
W, H, K, FPS = 270, 480, 4, 30
TOTAL = 10 * FPS
XF = (138, 162)                      # dither geçişi (kare): A'dan B'ye
SPIN = (15, 135)                     # küpün yarım turu
SLIDE = (170, 292)                   # kameranın sağa kayması
SLIDE_DIST = 3.0                     # dünya birimi (scale 16 → ~48 px)
TEXTBOX = (17, 94, 239, 128)         # üst bant, güvenli kutunun içinde
TILT, YAW0 = -0.5, 0.35              # küp hafif yukarıdan, köşesi öne dönük başlar


# ---------------------------------------------------------------- sahne A: perspektif küp
CAM_A = Camera(eye=(0, 0, -6), focal=150, center=(135, 120))
BOX_A = (0, 50, W, 330)
SCENE_A = Scene3D(CAM_A)
SCENE_A.add("cube", make_cube(2.2), ramp="blood")


def spin_angle(f):
    return tween(f, *SPIN, 0.0, np.pi, ease="ease_in_out", ipx=False)   # ipx=False: açı yuvarlanmasın


def cube_model(f):
    return compose(rotate_x(TILT), rotate_y(YAW0 + spin_angle(f)))


def sky(seed):
    img = Image.new("RGB", (W, H), p["night"])
    dither_gradient(img, (0, 0, W, H), p["night"], p["bg2"])
    stars(img, p, seed=seed, n=70)
    moon(img, p, 222, 52, 13, body="moon", crater="light", halo="night")
    return img


def scene_a(f):
    img = sky(3)
    rt = SCENE_A.render(img, BOX_A, p, transforms={"cube": cube_model(f)})
    draw_mascot(img, p, 150, 186, "smirk")
    return img, rt


# ---------------------------------------------------------------- sahne B: izometrik şato
def scaled(t, sx, sy, sz):
    return compose(translate(t), np.diag([sx, sy, sz]))


BOX_B = (0, 60, W, 340)


def castle_scene(snap=True):
    s = Scene3D(Camera.isometric(scale=16, center=(135, 150), snap=snap))
    s.add("ground", make_plane(7, 7), ramp="stone", is_ground=True)
    s.add("wall", make_cube(1), scaled([0, 0.45, -0.7], 2.8, 0.9, 0.6), ramp="stone")
    s.add("tower_l", make_cube(1), scaled([-1.8, 1.1, -0.7], 0.9, 2.2, 0.9), ramp="stone")
    s.add("tower_r", make_cube(1), scaled([1.8, 1.1, -0.7], 0.9, 2.2, 0.9), ramp="stone")
    s.add("keep", make_cube(1.6), translate([0, 0.8, 0.6]), ramp="stone")
    s.add("roof", make_pyramid(1.6), translate([0, 2.4, 0.6]), ramp="blood")
    return s


SCENE_B = castle_scene(snap=True)


def cam_b(f, snap=True):
    c = Camera.isometric(scale=16, center=(135, 150), snap=snap)
    right = c.view()[0, :3]                                  # kameranın sağ ekseni (dünyada)
    c.move(right * tween(f, *SLIDE, 0.0, SLIDE_DIST, ease="ease_in_out", ipx=False))
    return c


def scene_b(f, scene=SCENE_B, snap=True):
    img = sky(5)
    rt = scene.render(img, BOX_B, p, camera=cam_b(f, snap))
    return img, rt


# ---------------------------------------------------------------- kare
def frame(f):
    if f < XF[0]:
        img, _ = scene_a(f)
    elif f >= XF[1]:
        img, _ = scene_b(f)
    else:
        k = (f - XF[0]) / (XF[1] - XF[0])
        img = ui_v2.dither_crossfade(scene_a(f)[0], scene_b(f)[0], k)

    def box(layer):
        inner = ui_v2.textbox_v2(layer, p, TEXTBOX)
        ui_v2.draw_words(layer, p, (inner[0] + 8, inner[1] + 4), "Bu küp gerçek 3D.".split(), f - 14, step=6)
    ui_v2.appear(img, box, f - 6, None, name="yazı kutusu")
    return img


def tracked_frame(f):
    safe_zone.begin_frame(f)
    try:
        return frame(f)
    finally:
        safe_zone.end_frame()


# ---------------------------------------------------------------- ölçüm
def step_jumps():
    """Dönüşte görünen bir yüzün en yakın rampa basamağının değiştiği kareler."""
    cube, ramp = make_cube(2.2), RAMPS["blood"]
    prev, jumps = None, []
    for f in range(0, XF[1]):
        m = cube_model(f)
        values = light_values(face_normals(transform_points(m, cube.vertices), cube.faces))
        _, _, idx = prepare_mesh(cube, m, CAM_A)
        now = {int(cube.polygon_of[i]): ramp.index(ramp_nearest(values[i], ramp)) for i in idx}
        if prev is not None:
            for k in now.keys() & prev.keys():
                if now[k] != prev[k]:
                    jumps.append((f, ["ön", "arka", "sol", "sağ", "alt", "üst"][k], ramp[prev[k]], ramp[now[k]]))
        prev = now
    return jumps


def _shift(a, b, max_shift=60):
    """b'nin 3D katmanı a'nınkinin tam piksel yatay kaydırması mı? (dx ya da None)"""
    for dx in range(-max_shift, max_shift + 1):
        if (np.roll(a.object_id, dx, axis=1) == b.object_id).all() and \
           (np.roll(a.color, dx, axis=1) == b.color).all():
            return dx
    return None


def camera_wobble(snap):
    """Kayma boyunca her kare bir öncekinin tam piksel kaydırması mı? (bozuk kare sayısı, adımlar)"""
    scene = castle_scene(snap)
    rts = [scene_b(f, scene, snap)[1] for f in range(SLIDE[0] - 1, SLIDE[1] + 2)]
    shifts = [_shift(a, b, 3) for a, b in zip(rts, rts[1:])]
    return sum(s is None for s in shifts), shifts


def report():
    j = step_jumps()
    print(f"dönüş: yüz rengi {len(j)} kez basamak atladı")
    for f, face, a, b in j:
        print(f"  kare {f} ({f / FPS:.2f} sn): {face} yüz {a} → {b}")
    bad, shifts = camera_wobble(snap=True)
    moved = sum(1 for s in shifts if s)
    print(f"kamera kayması (snap açık): {len(shifts)} kare geçişi, {bad} bozuk (şekil değişen) kare, "
          f"{moved} karede 1 px kayma, toplam {-sum(s for s in shifts if s)} px")
    bad_off, _ = camera_wobble(snap=False)
    print(f"karşılaştırma (snap kapalı olsaydı): {bad_off} karede şekil bozulurdu")


# ---------------------------------------------------------------- çıktı
def out(name):
    return output_path(f"demo_render3d/{name}")


def preview():
    safe_zone.reset()
    for f in (0, 60, 100, 150, 200, 290):
        im = tracked_frame(f)
        upscale(im, 2).save(out(f"prev_f{f:04d}.png"))
        upscale(safe_zone.overlay(im), 2).save(out(f"prev_f{f:04d}_safe.png"))
    safe_zone.check(strict=True)
    report()


def render_audio():
    song = Song([Bar("thin"), Bar("full"), Bar("full"), Bar("full"), Bar("full")], bpm=120)
    tl = AudioTimeline(fps=FPS).add(0, song.render(loop=True), bus="music")
    return write_wav(out("mix.wav"), tl.render(TOTAL, loop=True)["mix"])


def render_video():
    safe_zone.reset()
    frames = [tracked_frame(f) for f in range(TOTAL)]
    safe_zone.check(strict=True)                    # taşma/çakışma varsa dosya yazılmadan durur
    silent = out("silent.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W * K}x{H * K}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-level", "4.1", "-movflags", "+faststart", silent]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for im in frames:
        pr.stdin.write(crt_finish(upscale(im, K), K).tobytes())
    pr.stdin.close()
    pr.wait()
    final = output_path("demo_render3d.mp4")
    mux(silent, render_audio(), final)
    print(final)
    return frames


def render_gif(scale=2):
    """docs/render3d_demo.gif: CRT bitişi yok, x2 nearest. Palet zaten küçük, GIF iyi sıkışır."""
    frames = [frame(f) for f in range(TOTAL)]
    big = [upscale(im, scale).convert("P", palette=Image.ADAPTIVE, colors=32) for im in frames]
    path = ROOT / "docs" / "render3d_demo.gif"
    big[0].save(path, save_all=True, append_images=big[1:], duration=1000 // FPS, loop=0,
                optimize=True, disposal=1)
    print(path, f"{path.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    if "--preview" in sys.argv:
        preview()
    elif "--gif" in sys.argv:
        render_gif()
    else:
        render_video()
        report()
