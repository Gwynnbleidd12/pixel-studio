"""Regression testi: motor değişikliği mevcut çıktıları bozdu mu?

Her kontrol bir dizi "parça" üretir (video karesi, banner, WAV baytları...) ve her
parçanın SHA-256 özetini alır. Özetler tools/regression_baseline.json'a kaydedilir.
Sonraki çalıştırmada aynı parçalar yeniden üretilir ve karşılaştırılır.

Kullanım:
  python tools/regression.py            # karşılaştır, fark varsa hangi karede olduğunu söyler
  python tools/regression.py --update   # şu anki çıktıyı yeni referans olarak kaydet
  python tools/regression.py video      # sadece adında "video" geçen kontrolleri çalıştır

Neden kare kare özet? Tek bir özet "bir şey değişti" der; kare listesi "346-419 arası
değişti" der. İkincisi, değişikliğin beklenen yerde olup olmadığını gösterir.
"""
import sys, json, hashlib, runpy, subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
BASELINE = ROOT / "tools" / "regression_baseline.json"
PALETTE_NAMES = ["blood_coal", "crt_green", "night_synth", "rose"]


def h(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]  # 16 hane, çakışma için fazlasıyla yeter


# ---------------------------------------------------------------- KONTROLLER
def video_frames(rel_path, palette):
    """Video modülünü verilen paletle yükler, her karenin küçük (büyütülmemiş) halini özetler.
    Büyütme ve CRT deterministik, küçük kare aynıysa büyük kare de aynıdır."""
    old_argv = sys.argv
    sys.argv = [rel_path, palette]  # video.py paleti sys.argv'den okuyor
    try:
        mod = runpy.run_path(str(ROOT / rel_path), run_name="regression")
    finally:
        sys.argv = old_argv
    n = int(mod["DUR"] * mod["FPS"])
    return [h(mod["frame"](i / mod["FPS"]).tobytes()) for i in range(n)]


def banner_image():
    mod = runpy.run_path(str(ROOT / "tools" / "banner.py"), run_name="regression")
    return [h(mod["banner"](mod["pal"]("blood_coal")).tobytes())]


def styleboard_panels():
    mod = runpy.run_path(str(ROOT / "tools" / "styleboard.py"), run_name="regression")
    return [h(mod["panel"](name)[0].tobytes()) for name in PALETTE_NAMES]


def audio_demo():
    """Demo seslerini bellekte üretir, WAV baytlarını özetler (aynı seed -> aynı bayt)."""
    mod = runpy.run_path(str(ROOT / "tools" / "audio_demo.py"), run_name="regression")
    return [h(b) for b in mod["build_all_bytes"]()]


def video002_main():
    """Video 002'nin ANA bölümü (intro'dan sonraki 2160 kare). Referans v1'in (intro/outro
    eklenmeden önceki) kareleri: intro/outro değişse bile bu bölüm hiç değişmemeli."""
    old_argv = sys.argv
    sys.argv = ["video.py", "--none", "--layout", "v2"]   # v2 yerleşimi: yayınlanmış sürüm
    try:
        mod = runpy.run_path(str(ROOT / "videos/002_frame_budget/video.py"), run_name="regression")
    finally:
        sys.argv = old_argv
    off = mod.get("INTRO", 0)
    return [h(mod["frame"](off + i).tobytes()) for i in range(mod["TOTAL"])]


def video002_full(layout):
    """Video 002'nin bütün kareleri (intro + ana + outro), verilen yerleşimle.
    'safe' = v3 (güvenli alan), 'v2' = yayınlanmış v2."""
    old_argv = sys.argv
    sys.argv = ["video.py", "--none", "--layout", layout]
    try:
        mod = runpy.run_path(str(ROOT / "videos/002_frame_budget/video.py"), run_name="regression")
    finally:
        sys.argv = old_argv
    return [h(mod["frame"](i).tobytes()) for i in range(mod["FULL"])]


def layout_v2_demo():
    """Bant düzeninin (safe_zone.use_layout("v2")) varsayılan HUD konumları. Ayrıca bu
    sahnenin güvenli alan kontrolünden (taşma + çakışma) temiz geçtiğini doğrular."""
    from engine.props import pal, hud_badge, y2k_window, draw_text, budget_bar, chapter_tag, fps_counter
    from engine import safe_zone as sz
    from PIL import Image
    p = pal("blood_coal")
    sz.use_layout("v2")
    img = Image.new("RGB", (270, 480), p["night"])
    sz.reset(); sz.begin_frame(0)
    hud_badge(img, p, "720 KAT YAVAŞ", "pause")
    ix0, iy0, _, _ = y2k_window(img, p, sz.textbox_rect(1))
    draw_text(img, (ix0 + 6, iy0 + 1), "Hangi tuşa basıldı?", p["light"], "title", 16)
    budget_bar(img, p, [(4, "moon"), (6, "accent")], max_ms=22)
    chapter_tag(img, p, 1, "GİRDİ")
    fps_counter(img, p, 60)
    sz.end_frame()
    sz.check(strict=True, quiet=True)
    return [h(img.tobytes())]


def end_card_outro():
    """engine/end_card.outro_window (3 ifade) ve sfx.chime."""
    from engine.end_card import outro_window
    from engine.pixelkit import pal
    import numpy as np
    from engine.audio import sfx, wav_bytes
    p = pal("blood_coal")
    imgs = [outro_window("Gwynbleiddev", "Oyunların perde arkası için takip et.", e, p=p,
                         hi=("takip et.",)) for e in ("idle", "blink", "smirk")]
    return [h(i.tobytes()) for i in imgs] + [h(wav_bytes(np.column_stack([sfx.chime()] * 2)))]


def video003_v2():
    """Video 003'ün bütün kareleri (stil v2, font düzeltmesinden sonra: 003_rubber_band_v2.mp4)."""
    old_argv = sys.argv
    sys.argv = ["video.py", "--none"]
    try:
        mod = runpy.run_path(str(ROOT / "videos/003_rubber_band/video.py"), run_name="regression")
    finally:
        sys.argv = old_argv
    return [h(mod["frame"](i).tobytes()) for i in range(mod["TOTAL"])]


CHECKS = {f"video001_{pn}": (lambda pn=pn: video_frames("videos/001_rage_pingpong/video.py", pn))
          for pn in PALETTE_NAMES}
CHECKS["banner"] = banner_image
CHECKS["styleboard"] = styleboard_panels
CHECKS["video002_main"] = video002_main
CHECKS["end_card_outro"] = end_card_outro
CHECKS["layout_v2_demo"] = layout_v2_demo
CHECKS["video002_v2"] = lambda: video002_full("v2")
CHECKS["video002_v3"] = lambda: video002_full("safe")
CHECKS["video003_v2"] = video003_v2
if (ROOT / "tools" / "audio_demo.py").exists():
    CHECKS["audio_demo"] = audio_demo


# ---------------------------------------------------------------- ÇALIŞTIRMA
def run_one(name):
    """Her kontrol ayrı süreçte: video modülleri global durum tutuyor, birbirine karışmasın."""
    out = subprocess.run([sys.executable, __file__, "--worker", name],
                         capture_output=True, text=True, cwd=ROOT)
    if out.returncode != 0:
        raise RuntimeError(f"{name} çöktü:\n{out.stderr}")
    return name, json.loads(out.stdout.strip().splitlines()[-1])


def ranges(idx):
    """[3,4,5,9] -> '3-5, 9'"""
    parts, start = [], None
    for i, v in enumerate(idx):
        if start is None:
            start = v
        if i == len(idx) - 1 or idx[i + 1] != v + 1:
            parts.append(f"{start}" if start == v else f"{start}-{v}")
            start = None
    return ", ".join(parts)


def main():
    if "--worker" in sys.argv:
        name = sys.argv[sys.argv.index("--worker") + 1]
        print(json.dumps(CHECKS[name]()))
        return 0
    update = "--update" in sys.argv
    filt = [a for a in sys.argv[1:] if not a.startswith("--")]
    names = [n for n in CHECKS if not filt or any(f in n for f in filt)]
    with ThreadPoolExecutor(max_workers=4) as ex:
        results = dict(ex.map(run_one, names))

    base = json.loads(BASELINE.read_text("utf-8")) if BASELINE.exists() else {}
    if update:
        base.update(results)
        BASELINE.write_text(json.dumps(base, indent=0) + "\n", "utf-8")
        for n in names:
            print(f"kaydedildi  {n}: {len(results[n])} parça")
        return 0

    failed = False
    for n in names:
        got, ref = results[n], base.get(n)
        if ref is None:
            print(f"YENİ      {n}: referans yok (--update ile kaydet)")
            continue
        diff = [i for i in range(max(len(got), len(ref)))
                if i >= len(got) or i >= len(ref) or got[i] != ref[i]]
        if diff:
            failed = True
            print(f"DEĞİŞTİ   {n}: {len(diff)}/{len(ref)} parça farklı -> {ranges(diff)}")
        else:
            print(f"aynı      {n}: {len(got)} parça")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
