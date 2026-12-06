"""Uyumluluk: iki el kılıcı artık engine/sprites/sword.py içinde (çelik bıçak, kırmızı damarlar).

İlk sürümdeki bordo bıçak, ONAY 4'teki istekle çelik + damarlı bıçakla değiştirildi.
knight_mascot bu modülden çizer; ölçüler ve tutma noktaları aynı kaldığı için pozlar
değişmeden oturur.
"""
from .sword import (greatsword_frames, draw_greatsword,              # noqa: F401
                    GS_BLADE as BLADE, GS_LENGTH as LENGTH)
