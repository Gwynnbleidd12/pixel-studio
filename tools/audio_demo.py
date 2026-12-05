"""Ses motorunun dinleme demoları -> output/audio_demo/

  sfx_showcase.wav      her efekt sırayla, arada 0,5 sn boşluk
  music_demo.wav        120 BPM, 10 ölçü: 2 full, 1 thin, 1 break, 4 build, 2 full
  click_train_demo.wav  8 sn, saniyede 2 tıktan 60 tıka

Hepsi AudioTimeline üzerinden kurulur; yani videoda kullanılacak yolun aynısı.
Kullanım: python tools/audio_demo.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine.audio import *
from engine.pixelkit import output_path

GAP = sec(0.5)  # 15 kare

# Efekt sırası: dinlerken hangisinin çaldığını konsoldaki listeden takip et
SHOWCASE = [
    ("tick", lambda: sfx.tick()),
    ("key_click", lambda: sfx.key_click()),
    ("blip", lambda: sfx.blip()),
    ("jump", lambda: sfx.jump()),
    ("land", lambda: sfx.land()),
    ("wing_flap", lambda: sfx.wing_flap()),
    ("hitbox_beep", lambda: sfx.hitbox_beep()),
    ("layer_note D4", lambda: sfx.layer_note(62)),
    ("layer_note F4", lambda: sfx.layer_note(65)),
    ("layer_note A4", lambda: sfx.layer_note(69)),
    ("buffer_swap", lambda: sfx.buffer_swap()),
    ("tape_stop", lambda: sfx.tape_stop()),
    ("glitch", lambda: sfx.glitch()),
    ("x2_riser", lambda: sfx.x2_riser()),
]

# Videonun müzik akışı taslağı. Sondaki A, başa sarınca Dm'ye çözülür (loop).
MUSIC_BARS = [
    Bar("full", "Dm"), Bar("full", "Bb"),
    Bar("thin", "Gm"),
    Bar("break", "A"),
    Bar("build", "A"), Bar("build", "A"), Bar("build", "A"), Bar("build", "A"),
    Bar("full", "Gm"), Bar("full", "A"),
]


def sfx_showcase():
    """Her efekt bir öncekinin bittiği karenin 15 kare sonrasında başlar."""
    cues, frame, listing = [], GAP, []
    for name, make in SHOWCASE:
        snd = make()
        cues.append(cue(frame, name, sound=snd))
        listing.append((name, frame / FPS))
        frame += -(-len(snd) // SPF) + GAP  # -(-a//b) = yukarı yuvarlanmış bölme
    tl = Cues(cues).to_timeline(AudioTimeline())
    return tl.render(frame)["mix"], listing


def music_demo():
    song = Song(MUSIC_BARS, bpm=120)
    tl = Cues([cue(0, "music", sound=song.render(loop=True), bus="music")]).to_timeline(AudioTimeline())
    return tl.render(song.frames)["mix"], [(f"ölçü {i + 1}: {b.level} {b.chord}", song.bar_frame(i) / FPS)
                                            for i, b in enumerate(MUSIC_BARS)]


def click_train_demo():
    audio, ticks = click_train(2, 60, seconds=8.0)
    tl = Cues([cue(0, "click_train", sound=audio, bus="ticks")]).to_timeline(AudioTimeline())
    marks = [(f"{r} tık/sn", t) for r, t in ((2, 0), (5, 2.16), (15, 4.75), (30, 6.37), (60, 8.0))]
    return tl.render(sec(8.0))["mix"], marks


DEMOS = {"sfx_showcase.wav": sfx_showcase, "music_demo.wav": music_demo,
         "click_train_demo.wav": click_train_demo}


def build_all_bytes():
    """Regression testi için: dosyaya yazmadan WAV baytları."""
    return [wav_bytes(fn()[0]) for fn in DEMOS.values()]


def phone_sim(stereo):
    """Kaba telefon hoparlörü taklidi: 300 Hz altını ve 7 kHz üstünü keser (iki kez
    filtreleyerek eğimi dikleştirir). Kulaklıkla dinleyip 'bas telefonda kalıyor mu?'
    sorusunu cevaplamak için. Sadece kontrol amaçlı, videoya girmez."""
    out = stereo.copy()
    for ch in range(2):
        x = out[:, ch]
        for _ in range(2):
            x = synth.lowpass(synth.highpass(x, 300), 7000)
        out[:, ch] = x
    return out * (CEILING / max(1e-9, abs(out).max()))


if __name__ == "__main__":
    for fname, fn in DEMOS.items():
        audio, listing = fn()
        path = write_wav(output_path(f"audio_demo/{fname}"), audio)
        if "--phone" in sys.argv:
            write_wav(output_path(f"audio_demo/phone_sim/{fname}"), phone_sim(audio))
        print(f"\n{path}  ({len(audio) / SR:.1f} sn)")
        for name, t in listing:
            print(f"  {t:5.2f} sn  {name}")
