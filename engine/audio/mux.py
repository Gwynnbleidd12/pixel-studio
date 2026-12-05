"""mux: render edilmiş sessiz MP4 ile mix.wav'ı tek MP4'te birleştirir.

Video yeniden kodlanmaz (-c:v copy): motorun ürettiği H.264 High 4.1 akışı olduğu gibi
kopyalanır, kalite kaybı yok ve saniyeler sürer. Ses AAC 192k'ya çevrilir (MP4'te
WAV taşınmaz; AAC her telefonda çalar). +faststart: dosyanın 'içindekiler' kısmı başa
alınır, WhatsApp ve tarayıcı dosya inmeden oynatmaya başlar.

reencode=True: kaynak video motor dışından geldiyse (profil/level bilinmiyorsa),
görüntü kanal ayarlarıyla yeniden kodlanır.
"""
import subprocess

VIDEO_ARGS = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
              "-profile:v", "high", "-level", "4.1"]


def mux(video_path, audio_path, out_path, reencode=False):
    vcodec = VIDEO_ARGS if reencode else ["-c:v", "copy"]
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-i", str(video_path), "-i", str(audio_path),
           "-map", "0:v:0", "-map", "1:a:0",
           *vcodec,
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-shortest",                     # ses ya da görüntüden kısa olanda bit
           "-movflags", "+faststart", str(out_path)]
    subprocess.run(cmd, check=True)
    return out_path
