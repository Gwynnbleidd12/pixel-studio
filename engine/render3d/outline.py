"""render3d kontur: obje kenarlarına 1 piksellik bg0 çizgi (render bittikten sonra, tamponlardan).

Kural: yan yana (sağ/sol/üst/alt) iki piksel arasında
- object_id farklıysa (başka obje ya da boşluk), ya da
- derinlik farkı, yakın olanın derinliğinin depth_threshold katından büyükse (aynı obje kendi
  önünde: örn. kolun gövdenin önünden geçmesi)
bir kenar vardır. Kenarın KAMERAYA YAKIN tarafındaki piksel boyanır. Böylece çizgi öndeki
objeye aittir, arkadakinin şeklini yemez ve kalınlık hep 1 pikseldir. Boşlukla komşu piksel
her zaman objenin kendi kenar pikselidir (boşluğun derinliği sonsuz).
Değen objelerde (derinlik sıçraması yok) çizgi BÜYÜK object_id'li objeye gider: zemine en küçük
id'yi ver, çizgi üstündeki objenin kenarında kalsın.

    rt = RenderTarget(); draw_shaded_mesh(rt, ...); apply_outline(rt, p); rt.composite(img)
"""
import numpy as np


def outline_mask(rt, depth_threshold=0.1):
    """Kontur çizilecek pikseller (H,W) bool. Sadece boyanmış pikseller işaretlenir."""
    oid, d = rt.object_id, rt.depth
    mask = np.zeros(oid.shape, dtype=bool)
    # iki yön: yatay komşular (x, x+1) ve dikey komşular (y, y+1)
    for a, b in ((np.s_[:, :-1], np.s_[:, 1:]), (np.s_[:-1, :], np.s_[1:, :])):
        da, db = d[a], d[b]
        near = np.minimum(da, db)
        with np.errstate(invalid="ignore"):            # inf - inf: ikisi de boş, kenar değil
            jump = np.abs(da - db) > depth_threshold * near
        edge = (oid[a] != oid[b]) | jump
        edge &= np.isfinite(near)                       # en az biri boyanmış olmalı
        # derinlik sıçraması varsa yakın olan boyanır; yoksa (iki obje birbirine değiyor,
        # derinlikleri neredeyse eşit) büyük object_id'li olan boyanır. Eşitte "yakın olan"
        # pikselden piksele taraf değiştirir ve çizgi kesik kesik olur; id kuralı hep aynı taraf.
        a_wins = np.where(jump, da <= db, oid[a] > oid[b])
        mask[a] |= edge & a_wins
        mask[b] |= edge & ~a_wins
    return mask


def apply_outline(rt, p, outline_color="bg0", depth_threshold=0.1, enabled=True, only_ids=None):
    """Konturu RenderTarget'ın renk tamponuna basar. enabled=False: hiçbir şey yapmaz.
    outline_color: palet rolü (varsayılan bg0). only_ids: verilirse sadece bu objelerin
    piksellerine çizgi basılır (Scene3D'de konturu kapalı objeler için).
    Döner: boyanan piksellerin maskesi."""
    if not enabled:
        return np.zeros(rt.object_id.shape, dtype=bool)
    mask = outline_mask(rt, depth_threshold)
    if only_ids is not None:
        mask &= np.isin(rt.object_id, list(only_ids))
    rt.color[mask] = p[outline_color]
    return mask
