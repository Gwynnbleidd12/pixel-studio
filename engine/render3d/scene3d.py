"""render3d sahne: objeler + ışık + kamera → mevcut Pillow tuvalinin bir bölgesine çizim.

Scene3D ZAMAN TUTMAZ. Açı, kamera konumu gibi her şey render çağrısına dışarıdan verilir;
video kodu bunları kendi cues + easing sisteminden hesaplar:

    scene = Scene3D(Camera.isometric(scale=18, center=(118, 120), snap=True))
    scene.add("ground", make_plane(6, 6), ramp="stone", is_ground=True)
    scene.add("cube", make_cube(2), translate([0, 1, 0]), ramp="blood")

    def frame(f):                                            # f: kare numarası
        img = arka_plan(f)                                   # 2D gök, dither...
        # zaman video kodunda; ipx=False: açı piksele yuvarlanmasın
        angle = tween(f, 0, 120, 0.0, 2 * np.pi, ease="linear", ipx=False)
        scene.render(img, box=(17, 100, 254, 340), p=p,
                     transforms={"cube": compose(translate([0, 1, 0]), rotate_y(angle))})
        draw_mascot(img, ...); hud(...)                      # 2D önde
        return img

Arka plan şeffaf: 3D'nin boyamadığı piksellere dokunulmaz. Yazı ve HUD güvenli kutuda
(x 17-240, y 68-312) kalır; 3D sahne arka plan olduğu için kutunun dışına taşabilir.
"""
from dataclasses import dataclass, field

import numpy as np
from PIL import Image

from .outline import apply_outline
from .raster import RenderTarget
from .shading import DEFAULT_LIGHT, RAMPS, draw_shaded_mesh


@dataclass
class SceneObject:
    name: str
    mesh: object
    model: np.ndarray = field(default_factory=lambda: np.eye(4))   # varsayılan dönüşüm
    ramp: str = "stone"                                              # RAMPS içindeki ad
    outline: bool = True
    is_ground: bool = False
    visible: bool = True


class Scene3D:
    """Objeler, ışık ve kamera. object_id'leri sahne kendisi verir:
    is_ground=True objeler EN KÜÇÜK id'leri alır (1, 2, ...), diğerleri ekleme sırasıyla sonra.
    Böylece kontur, değen objelerde hep zeminin değil üstteki objenin kenarına basılır."""

    def __init__(self, camera, to_light=DEFAULT_LIGHT, wrap=1.0, outline_color="bg0",
                 depth_threshold=0.1, face_dither=False):
        self.camera = camera
        self.to_light, self.wrap = to_light, wrap
        self.outline_color, self.depth_threshold = outline_color, depth_threshold
        self.face_dither = face_dither
        self.objects = []

    def add(self, name, mesh, model=None, ramp="stone", outline=True, is_ground=False):
        """Obje ekler. model: varsayılan dönüşüm (render'da transforms ile ezilebilir)."""
        if any(o.name == name for o in self.objects):
            raise ValueError(f"aynı adda obje var: {name!r}")
        if ramp not in RAMPS:
            raise ValueError(f"bilinmeyen rampa {ramp!r}; seçenekler: {sorted(RAMPS)}")
        obj = SceneObject(name, mesh, np.eye(4) if model is None else np.asarray(model, float),
                          ramp, outline, is_ground)
        self.objects.append(obj)
        return obj

    def object_ids(self):
        """{ad: object_id}. Zeminler önce (1'den başlar), sonra diğerleri ekleme sırasıyla."""
        ordered = [o for o in self.objects if o.is_ground] + [o for o in self.objects if not o.is_ground]
        return {o.name: k + 1 for k, o in enumerate(ordered)}

    def render(self, img, box, p, camera=None, transforms=None, outline=True):
        """Sahneyi img'nin box=(x0, y0, x1, y1) bölgesine çizer (x1, y1 hariç).
        camera / transforms: bu kare için dışarıdan gelen kamera ve {ad: model} dönüşümleri.
        Kameranın center'ı kutunun içindeki koordinattır (kutunun sol üstü = 0, 0).
        Döner: RenderTarget (tamponlar; test ve hata ayıklama için)."""
        if img.mode != "RGB":
            raise ValueError("render RGB tuval ister")
        x0, y0, x1, y1 = box
        if not (0 <= x0 < x1 <= img.width and 0 <= y0 < y1 <= img.height):
            raise ValueError(f"box {box} tuvalin ({img.width}x{img.height}) içinde olmalı")
        cam = camera or self.camera
        transforms = transforms or {}
        ids = self.object_ids()
        rt = RenderTarget(x1 - x0, y1 - y0)
        for o in self.objects:
            if not o.visible:
                continue
            draw_shaded_mesh(rt, p, o.mesh, transforms.get(o.name, o.model), cam, RAMPS[o.ramp],
                             to_light=self.to_light, wrap=self.wrap, object_id=ids[o.name],
                             face_dither=self.face_dither)
        if outline:
            apply_outline(rt, p, self.outline_color, self.depth_threshold,
                          only_ids={ids[o.name] for o in self.objects if o.outline})
        # şeffaf birleştirme: sadece boyanan pikseller kutuya yazılır
        region = np.array(img.crop(box))
        mask = rt.filled
        region[mask] = rt.color[mask]
        img.paste(Image.fromarray(region, "RGB"), (x0, y0))
        return rt
