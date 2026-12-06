"""Yazı aralığı karşılaştırması: aynı cümle stil v1 (eski) ve v2 (düzeltilmiş) aralıkla.

Kullanım:
  python tools/font_compare.py                          # varsayılan cümle
  python tools/font_compare.py "Başka bir cümle."
Çıktı: output/font_fix/before_after.png (dosya varsa _2, _3 ... eki alır, üstüne yazılmaz)

Her satırın altında iki ölçü yazar:
  kelime arası: kelimeler arasındaki en dar mürekkep boşluğu (px)
  harf arası en büyük: bir kelimenin içinde, alt yarıda en geniş boş sütun dizisi (px);
  "r"nin kancası altındaki boşluk burada görünür. Kelime arası bundan büyük olmalı.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from PIL import Image
from engine.pixelkit import pal, draw_text, text_width, output_path
from engine import style

SENTENCE = "Oyunların perde arkası için takip et."
SCALE = 3


def ink_cols(img, y0, y1, bg):
    a = np.array(img)[y0:y1]
    return np.any(np.any(a != bg, axis=-1), axis=0)


def runs(mask):
    """Boş (False) sütun dizilerinin uzunlukları ve konumları."""
    out, start = [], None
    for i, v in enumerate(mask):
        if not v and start is None:
            start = i
        if v and start is not None:
            out.append((start, i - start)); start = None
    return out


def measure(sentence, size):
    """Kelime arası en dar boşluk ve kelime içi (alt yarı) en geniş boşluk."""
    p = pal("blood_coal")
    w = text_width(sentence, "title", size) + 20
    img = Image.new("RGB", (w, size * 2), p["bg0"])
    draw_text(img, (10, 0), sentence, p["light"], "title", size)
    a = np.array(img)
    rows = np.where(np.any(np.any(a != p["bg0"], -1), 1))[0]
    full = ink_cols(img, 0, size * 2, p["bg0"])
    # kelime sınırları: her kelimenin x aralığı
    x, words = 10, []
    for word in sentence.split(" "):
        ww = text_width(word, "title", size)
        words.append((x, x + ww)); x += ww + text_width(" ", "title", size)
    word_gaps = []
    for (a0, a1), (b0, b1) in zip(words, words[1:]):
        right = max(i for i in range(a0, a1 + 2) if i < len(full) and full[i])
        left = min(i for i in range(b0 - 2, b1) if full[i])
        word_gaps.append(left - right - 1)
    # x-height bandı (alt yarı): küçük harflerin gövdesi
    base = rows.max()
    band = ink_cols(img, base - size // 3, base - size // 8, p["bg0"])
    inner = 0
    for a0, a1 in words:
        seg = band[a0:a1]
        nz = np.where(seg)[0]
        if len(nz) < 2:
            continue
        for s, n in runs(seg[nz[0]:nz[-1] + 1]):
            inner = max(inner, n)
    return min(word_gaps), inner


def render(sentence, styles=("v1", "v2"), sizes=(16, 32)):
    p = pal("blood_coal")
    rows = []
    for size in sizes:
        for st in styles:
            style.use(st)
            w = text_width(sentence, "title", size)
            gap, inner = measure(sentence, size)
            label = f"{'ÖNCE (v1)' if st == 'v1' else 'SONRA (v2)'}  Pixelify {size}"
            info = f"kelime arası {gap} px  ·  kelime içi en geniş boşluk {inner} px"
            rows.append((label, info, size, st, w))
    style.use("v1")
    W = max(r[4] for r in rows) + 24
    W = max(W, 300)
    H = sum(r[2] * 2 + 44 for r in rows) + 10
    img = Image.new("RGB", (W, H), p["bg0"])
    y = 8
    for label, info, size, st, w in rows:
        style.use("v1")
        draw_text(img, (12, y), label, p["accent"] if st == "v2" else p["moon"], "body", 16)
        draw_text(img, (12, y + 14), info, p["mid"] if st == "v1" else p["light"], "body", 16)
        style.use(st)
        draw_text(img, (12, y + 34), sentence, p["light"], "title", size)
        y += size * 2 + 44
    style.use("v1")
    return img.resize((W * SCALE, H * SCALE), Image.NEAREST)


def free_path(rel):
    path = Path(output_path(rel))
    n = 2
    while path.exists():
        path = path.with_name(f"{Path(rel).stem}_{n}{path.suffix}"); n += 1
    return str(path)


if __name__ == "__main__":
    s = " ".join(a for a in sys.argv[1:] if not a.startswith("--")) or SENTENCE
    out = free_path("font_fix/before_after.png")
    render(s).save(out)
    for size in (16, 32):
        for st in ("v1", "v2"):
            style.use(st)
            print(st, size, "kelime arası / kelime içi en geniş:", measure(s, size))
    print(out)
