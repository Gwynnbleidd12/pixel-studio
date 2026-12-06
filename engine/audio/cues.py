"""cues: görüntü ve sesin TEK kaynaktan okuduğu olay listesi.

SORUN: Ses kodu "zıplama 45. karede" der, görüntü kodu "zıplama 1,5. saniyede" der.
Biri değişince öteki unutulur, ses kayar.
ÇÖZÜM: Sahne kodu bir kez CUES listesi yazar. Ses tarafı listeden timeline'ı kurar,
görüntü tarafı her karede aynı listeye "şu an ne oluyor?" diye sorar.

    CUES = Cues([
        cue(bar(0),         "music",   sound=song.render(), bus="music"),
        cue(sec(1.5),       "jump"),                        # ses: sfx.jump (adından)
        cue(sec(1.5) + 12,  "land"),
        cue(beat(8),        "chapter", sound=None, number=1, text="ÇİZİM"),  # sessiz
    ])
    CUES.to_timeline(tl)                         # ses tarafı
    c = CUES.last("chapter", frame)              # görüntü: son bölüm etiketi
    if CUES.age("jump", frame) < 6: ...          # görüntü: zıplamanın kaçıncı karesi?

Bir cue'nun data'sında mute=N varsa ses tarafı o kareden itibaren N kare boyunca
mute_buses'ı (varsayılan müzik) susturur (mute_at: cue karesine göre kayma).

Zaman hep KARE cinsinden tam sayı. sec(), beat(), bar() yardımcıları çevirir.
"""
from dataclasses import dataclass, field, replace
import bisect
import numpy as np
from .synth import FPS, spf
from . import sfx as _sfx


def sec(s, fps=FPS):
    """Saniye -> kare (en yakın)."""
    return int(round(s * fps))


def beat(n, bpm=120, fps=FPS):
    """n. vuruş -> kare. 120 BPM'de vuruş = 15 kare (30 fps), 30 kare (60 fps)."""
    return n * fps * 60 // bpm


def bar(n, bpm=120, beats_per_bar=4, fps=FPS):
    """n. ölçü -> kare. 120 BPM'de ölçü = 60 kare (30 fps), 120 kare (60 fps)."""
    return beat(n * beats_per_bar, bpm, fps)


@dataclass
class Cue:
    frame: int
    kind: str
    sound: object = "auto"   # "auto" = sfx'te aynı adlı efekt; None = sessiz; dizi ya da fonksiyon
    gain: float = 1.0
    pan: float = 0.0
    bus: str = "sfx"
    data: dict = field(default_factory=dict)   # görüntü tarafının ihtiyaç duyduğu her şey

    def audio(self):
        """Bu cue'nun sesi (yoksa None)."""
        s = self.sound
        if isinstance(s, str):  # dizi ile "==" karşılaştırması yapmamak için önce tür kontrolü
            if s == "auto":
                fn = _sfx.REGISTRY.get(self.kind)
                return fn() if fn else None
            return _sfx.REGISTRY[s]()
        if callable(s):
            return s()
        return s

    def __getitem__(self, key):  # cue["text"] kısayolu
        return self.data[key]


def cue(frame, kind, sound="auto", gain=1.0, pan=0.0, bus="sfx", **data):
    return Cue(int(frame), kind, sound, gain, pan, bus, data)


class Cues:
    def __init__(self, items):
        self.items = sorted(items, key=lambda c: c.frame)
        self._frames = [c.frame for c in self.items]

    def __iter__(self):
        return iter(self.items)

    def __len__(self):
        return len(self.items)

    def extend(self, more):
        return Cues(self.items + list(more))

    def shifted(self, offset):
        """Bütün cue'ları 'offset' kare kaydırılmış yeni bir liste. Başa intro eklemek için
        (shifted(+120)) ya da kaydırılmış bir bölümü kendi yerel karesiyle okumak için
        (shifted(-120)). Ses içindeki örnek ofseti (data['offset']) kare içi, değişmez."""
        return Cues([replace(c, frame=c.frame + offset) for c in self.items])

    # ------------------------------------------------ görüntü tarafı
    def at(self, frame, kind=None):
        """Tam bu karede başlayan cue'lar."""
        i, j = bisect.bisect_left(self._frames, frame), bisect.bisect_right(self._frames, frame)
        return [c for c in self.items[i:j] if kind is None or c.kind == kind]

    def last(self, kind, frame):
        """Bu kareye kadar (dahil) başlamış en son 'kind' cue'su; yoksa None."""
        j = bisect.bisect_right(self._frames, frame)
        for c in reversed(self.items[:j]):
            if c.kind == kind:
                return c
        return None

    def age(self, kind, frame):
        """Son 'kind' cue'sundan bu yana geçen kare sayısı (0 = tam bu kare).
        Hiç olmadıysa çok büyük bir sayı döner; 'age < 6' gibi testler güvenle çalışır."""
        c = self.last(kind, frame)
        return frame - c.frame if c else 10 ** 9

    def between(self, kind, f0, f1):
        """[f0, f1) aralığındaki 'kind' cue'ları."""
        i, j = bisect.bisect_left(self._frames, f0), bisect.bisect_left(self._frames, f1)
        return [c for c in self.items[i:j] if c.kind == kind]

    # ------------------------------------------------ ses tarafı
    def to_timeline(self, tl):
        """Sesi olan her cue'yu timeline'a ekler. Aynı ses defalarca üretilmesin diye
        'auto' ve isimli efektler bir kez sentezlenip saklanır (deterministik oldukları
        için sonuç aynıdır)."""
        cache = {}
        for c in self.items:
            key = (c.kind, c.sound) if isinstance(c.sound, str) else None
            if key is not None and key in cache:
                snd = cache[key]
            else:
                snd = c.audio()
                if key is not None:
                    cache[key] = snd
            if snd is not None:
                tl.add(c.frame, snd, c.gain, c.pan, c.bus, c.data.get("offset", 0))
            if c.data.get("mute"):           # ör. hit stop: donma boyunca müzik susar
                tl.mute(c.frame + c.data.get("mute_at", 0), c.data["mute"], c.data.get("mute_buses", ("music",)))
        return tl


def song_cues(song, start_frame=0, kinds=("kick", "snare"), fps=FPS):
    """Şarkının vuruşlarını SESSİZ cue'lara çevirir (görüntü vuruşa senkron olsun diye).
    Ses zaten şarkının kendisinde; burada sadece 'ne zaman' bilgisi var."""
    out = []
    for pos, name, bar_i, step, m in song.events():
        if name in kinds:
            out.append(cue(start_frame + pos // spf(fps), name, sound=None,
                           bar=bar_i, step=step, offset=pos % spf(fps)))
    return out


def tick_cues(tick_samples, start_frame=0, kind="tick", sound=None, bus="ticks", fps=FPS):
    """click_train'in tık konumlarını cue'lara çevirir. sound=None: ses zaten
    click_train dizisinde; bu cue'lar görüntünün tık anlarında yanıp sönmesi için."""
    return [cue(start_frame + int(s) // spf(fps), kind, sound=sound, bus=bus, offset=int(s) % spf(fps))
            for s in tick_samples]
