"""engine.audio: motorun ses tarafı (sentez, efekt, müzik, zaman çizelgesi).

Bağımlılık sadece numpy + stdlib (wave). 48 kHz, 16-bit, 30 fps -> kare başına 1600 örnek.
Kısa kullanım:
    from engine.audio import *
    song = Song([Bar("full", "Dm"), Bar("thin")])
    CUES = Cues([cue(0, "music", sound=song.render(), bus="music"), cue(sec(1), "jump")])
    CUES.to_timeline(tl := AudioTimeline()).render_stems(out_dir, total_frames)
"""
from .synth import SR, FPS, SPF, CEILING, frame_to_sample, spf, midi_to_hz, note
from . import synth, sfx, fx
from .click_train import click_train, tick_frames
from .sequencer import Song, Bar, PROGRESSION, CHORDS, MODES
from . import instruments
from .timeline import AudioTimeline, write_wav, wav_bytes
from .cues import Cue, Cues, cue, sec, beat, bar, song_cues, tick_cues
from .mux import mux
