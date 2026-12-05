"""grid: küçük sprite'ları karakter ızgarasından çizmek.

16x24 gibi küçük boyutlarda çizgi/elips gibi geometrik komutlar istediğimiz pikseli
tutturamaz. Bunun yerine sprite'ı harf harf yazarız: her harf bir palet ROLÜ.
    "..HHH.."    H = hair, S = skin, E = accent (göz)...
Böylece renkler yine paletten gelir (palet değişince sprite da değişir) ama her piksel
elle seçilmiş olur.
"""
from PIL import Image
import numpy as np

# Harf -> palet rolü. '.' şeffaf.
LEGEND = {
    "H": "hair", "h": "hair_hi", "W": "streak", "S": "skin", "s": "skin_sh", "K": "skin_dk",
    "L": "lid", "F": "fang", "C": "cloth", "c": "cloth_hi",
    "M": "main", "m": "main_dk", "R": "main2", "E": "accent", "G": "glow",
    "B": "bg0", "1": "bg1", "b": "bg2", "D": "mid", "w": "brown", "l": "light", "N": "moon",
    "n": "night",
}


def from_rows(rows, p, size=None, legend=LEGEND):
    """Satır listesinden RGBA görüntü. size verilirse tuval o boyutta olur (sol üst hizalı)."""
    h = len(rows)
    w = max(len(r) for r in rows)
    W, H = size or (w, h)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != "." and ch != " " and 0 <= x < W and 0 <= y < H:
                px[x, y] = p[legend[ch]] + (255,)
    return img


def stamp(dst, rows, p, ox=0, oy=0, legend=LEGEND):
    """Izgarayı var olan RGBA görüntünün (ox, oy) konumuna boyar ('.' dokunmaz)."""
    px = dst.load()
    W, H = dst.size
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            X, Y = x + ox, y + oy
            if ch not in ". " and 0 <= X < W and 0 <= Y < H:
                px[X, Y] = p[legend[ch]] + (255,)
    return dst


def outline(img, color):
    """Dolu alanı 1 px dışa büyütür, yeni kenarı 'color' ile boyar (4 komşu: köşeler
    yuvarlak kalır, küçük sprite'larda daha temiz)."""
    a = np.array(img)
    alpha = a[:, :, 3] > 0
    pad = np.pad(alpha, 1)
    grown = pad[1:-1, 1:-1] | pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    a[grown & ~alpha] = tuple(color) + (255,)
    return Image.fromarray(a)


def flip(img):
    """Sola bakan versiyon: yatay ayna."""
    return img.transpose(Image.FLIP_LEFT_RIGHT)
