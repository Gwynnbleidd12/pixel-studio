"""Güvenli alan ölçümü: bir videonun bütün karelerini bellekte çizer, render ve dosya yazma
yapmaz. Yazı/HUD öğelerinin güvenli kutunun dışına taşmasını ve birbirine çakışmasını
(ya da 4 pikselden yakın durmasını) listeler.

Kullanım:
  python tools/safe_check.py videos/002_frame_budget/video.py
  python tools/safe_check.py videos/002_frame_budget/video.py --layout v2   # videonun kendi argümanları geçer
  python tools/safe_check.py videos/001_rage_pingpong/video.py blood_coal
  python tools/safe_check.py ... --step 2      # her 2. kareyi ölç (hızlı)
  python tools/safe_check.py ... --strict-safe # uyarı varsa hata kodu

Video modülü "--none" argümanıyla yüklenir: hiçbir modül yüklenirken render başlatmaz
(hepsi __main__ kontrolü yapıyor). Kare fonksiyonu kare numarası (002: frame(f)) ya da
saniye (001: frame(t)) alabilir; FULL/TOTAL varsa numara, DUR varsa saniye kullanılır.
"""
import sys, runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import safe_zone


def frame_calls(mod):
    """Ölçülecek kareler: (kare no, çağrı) listesi."""
    if "FULL" in mod or "TOTAL" in mod:
        n = mod.get("FULL", mod.get("TOTAL"))
        return n, (lambda i: mod["frame"](i))
    fps = mod["FPS"]
    return int(mod["DUR"] * fps), (lambda i: mod["frame"](i / fps))


def main():
    args = sys.argv[1:]
    path = args[0]
    step = int(args[args.index("--step") + 1]) if "--step" in args else 1
    strict = "--strict-safe" in args
    passthru = [a for i, a in enumerate(args[1:], 1)
                if a not in ("--strict-safe",) and a != "--step" and args[i - 1] != "--step"]
    old = sys.argv
    sys.argv = [path] + passthru + ["--none"]   # 001 paleti argv[1]den okur
    try:
        mod = runpy.run_path(str(ROOT / path), run_name="safe_check")
    finally:
        sys.argv = old
    n, call = frame_calls(mod)
    safe_zone.reset()
    for i in range(0, n, step):
        safe_zone.begin_frame(i)
        try:
            call(i)
        finally:
            safe_zone.end_frame()
    print(f"{path} {' '.join(passthru)}: {len(range(0, n, step))} kare ölçüldü")
    try:
        safe_zone.check(strict=strict)
    except RuntimeError as e:
        print(e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
