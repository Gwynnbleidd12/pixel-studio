"""Her videonun ortak kapanış ekranı: maskot + kanal adı + veda."""
from .props import *
from .mascot import draw_mascot

CHANNEL = "Gwynbleiddev"
FAREWELL = ["Gününüz", "güzel", "geçsin"]
TALK_START, WORD_GAP = 0.75, 0.22  # saniye

def _expression(t):
    talk_end = TALK_START + WORD_GAP * len(FAREWELL) + 0.1
    if TALK_START <= t < talk_end:  # konuşurken ağız açılıp kapanır
        return "talk" if int((t - TALK_START) / 0.1) % 2 == 0 else "idle"
    if 0.45 <= t < 0.57:
        return "blink"
    return "smirk" if t > talk_end + 0.15 else "idle"

def end_card(size, p, t):
    """t: kapanışın içindeki saniye. Animasyon yaklaşık 1.7 sn'de tamamlanır."""
    W, H = size
    cx = W // 2
    img = Image.new("RGB", size, p["bg0"])
    dither_gradient(img, (0, 0, W, H), p["night"], p["bg0"])
    stars(img, p, seed=11, n=70, t=t)
    moon(img, p, cx, 190, 62, body="moon", crater="fang", halo="hair_hi")
    k = ease_out(min(1, t / 0.5))
    draw_mascot(img, p, cx - 48, 190 + int(16 * (1 - k)), _expression(t), scale=2)
    # pelerinin alt kenarı zemine otursun
    rect(img, (0, 302, W, H), p["bg0"])
    lw = int(100 * k)
    rect(img, (cx - lw, 302, cx + lw, 303), p["accent"])
    if t > 0.25:
        draw_text(img, (cx, 316), CHANNEL, p["light"], "title", 32, shadow=p["main"], center=True)
    n = int((t - TALK_START) / WORD_GAP) + 1 if t >= TALK_START else 0
    x = cx - text_width(" ".join(FAREWELL), "title", 16) // 2
    for word in FAREWELL[:n]:
        draw_text(img, (x, 360), word, p["accent"], "title", 16)
        x += text_width(word + " ", "title", 16)
    return img
