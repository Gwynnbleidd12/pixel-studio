"""timeline: sesleri video karelerine yerleştirir ve WAV dosyalarına yazar.

    tl = AudioTimeline()
    tl.add(45, sfx.jump(), gain=0.8, pan=-0.3)          # 45. karede zıplama, biraz solda
    tl.add(0, song.render(), bus="music")
    tl.render_stems("output/x/audio", total_frames=900)  # music/sfx/ticks/mix.wav

BUS: Aynı türden seslerin toplandığı kanal. Üç bus var: music, sfx, ticks. Her biri ayrı
bir WAV'a (stem) da yazılır; kurguda (DaVinci) müziği kısmak ya da tıkları kapatmak
gerekirse tek dosyayla oynamak yeter.

PAN: -1 tam sol, 0 orta, +1 tam sağ. 'Sabit güç' kuralıyla: sol = cos, sağ = sin.
Böylece ses ortadan kenara giderken toplam yüksekliği değişmez.

TEPE: mix önce yumuşak limiter'dan geçer, sonra tepe noktası tam -1 dBFS'e getirilir.
Stem'lere mix ile AYNI kazanç uygulanır; yani stem'leri kurguda üst üste koyarsan
(limiter'ın dokunduğu birkaç tepe dışında) mix'in aynısını elde edersin.
"""
import os, wave
import numpy as np
from .synth import SR, FPS, CEILING, soft_limit, frame_to_sample, spf

BUSES = ("music", "sfx", "ticks")


def pan_gains(pan):
    """Sabit güçlü pan: (-1..1) -> (sol, sağ) kazançları."""
    a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
    return np.cos(a), np.sin(a)


def write_wav(path, stereo):
    """(n, 2) float dizisini 16-bit stereo WAV'a yazar (stdlib wave).
    16-bit: her örnek -32768..32767 arası tam sayı. wave modülü dosyaya tarih vb.
    yazmaz; aynı dizi -> byte byte aynı dosya."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    pcm = np.round(np.clip(stereo, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return path


def wav_bytes(stereo):
    """write_wav ile aynı içerik, dosyaya yazmadan (hash testi için)."""
    import io
    buf = io.BytesIO()
    pcm = np.round(np.clip(stereo, -1, 1) * 32767).astype("<i2")
    with wave.open(buf, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


class AudioTimeline:
    def __init__(self, bus_gain=None, fps=FPS):
        """fps: videonun kare hızı (30 ya da 60). Kareler bu hıza göre örneğe çevrilir."""
        self.fps = fps
        self.spf = spf(fps)
        self.events = []  # (kare, ses, kazanç, pan, bus)
        self.mutes = []   # (kare, kaç kare, bus'lar): o aralıkta bus tamamen susar
        self.bus_gain = {"music": 0.8, "sfx": 1.0, "ticks": 0.6, **(bus_gain or {})}

    def add(self, frame, sound, gain=1.0, pan=0.0, bus="sfx", offset=0):
        """Sesi 'frame' karesinin başına koyar. offset: kare içinde ek örnek kayması
        (nadiren gerekir; ör. tıkların tam örneğine oturmak için)."""
        if bus not in BUSES:
            raise ValueError(f"bilinmeyen bus: {bus} (olanlar: {BUSES})")
        self.events.append((int(frame), np.asarray(sound, dtype=np.float64), gain, pan, bus, offset))
        return self

    def mute(self, frame, frames, buses=("music",), smooth=0.003):
        """[frame, frame+frames) aralığında verilen bus'ları susturur (hit stop'ta müzik
        kesilir). Kenarlar 'smooth' saniyelik kısa fade ile: kesik yerde tık olmasın.
        Müzik zamanı ilerlemeye devam eder; susma bitince kaldığı yerden değil, olması
        gereken yerden çalar (ölçüler görüntüyle hizalı kalır)."""
        self.mutes.append((int(frame), int(frames), tuple(buses), smooth))
        return self

    def _apply_mutes(self, name, out):
        from .fx import drop_beat
        for frame, frames, buses, smooth in self.mutes:
            if name in buses and frames > 0:
                a = frame_to_sample(frame, self.fps)
                for ch in range(out.shape[1]):
                    out[:, ch] = drop_beat(out[:, ch], a, frames * self.spf, smooth)
        return out

    def bus(self, name, total_frames, loop=False):
        """Bir bus'ın stereo (n, 2) dizisi; kazançlar uygulanmış, sınırlanmamış.
        loop=True: videonun sonunu taşan ses kuyrukları kesilmez, başa sarılır
        (video döngüde oynarken son karedeki efekt ilk karelerde sönmeye devam eder)."""
        n = total_frames * self.spf
        out = np.zeros((n, 2))
        for frame, snd, gain, pan, bus, offset in self.events:
            if bus != name:
                continue
            a = frame_to_sample(frame, self.fps) + offset
            if a >= n:
                continue
            l, r = pan_gains(pan)
            pos = 0
            while pos < len(snd):
                m = min(len(snd) - pos, n - a)
                out[a:a + m, 0] += snd[pos:pos + m] * gain * l
                out[a:a + m, 1] += snd[pos:pos + m] * gain * r
                pos += m
                if not loop:
                    break
                a = 0                     # taşan kısım baştan devam eder
        return self._apply_mutes(name, out) * self.bus_gain[name]

    def render(self, total_frames, loop=False):
        """Bütün bus'ları hesaplar, ortak master kazancını bulur.
        Döndürür: {"music":..., "sfx":..., "ticks":..., "mix":...} stereo diziler."""
        stems = {b: self.bus(b, total_frames, loop) for b in BUSES}
        mix = sum(stems.values())
        peak = np.max(np.abs(mix))
        if peak == 0:
            return {**stems, "mix": mix}
        # 1) limiter'ı biraz zorlayacak bir kazanç: en yüksek tepe ceiling'in %10 üstüne
        drive_gain = CEILING * 1.1 / peak
        limited = soft_limit(mix * drive_gain)
        # 2) limiter sonrası tepe tam -1 dBFS olsun
        post = CEILING / np.max(np.abs(limited))
        master = {"mix": limited * post}
        for b in BUSES:
            master[b] = soft_limit(stems[b] * drive_gain) * post
        return master

    def render_stems(self, out_dir, total_frames, loop=False):
        """music.wav, sfx.wav, ticks.wav ve mix.wav dosyalarını yazar, yollarını döndürür."""
        res = self.render(total_frames, loop)
        return {k: write_wav(os.path.join(out_dir, f"{k}.wav"), v) for k, v in res.items()}
