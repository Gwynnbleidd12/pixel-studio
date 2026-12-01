# pixel-studio

Python ile pixel art Shorts üreten bir video motoru. Sahneler kodla yazılır, motor onları 1080x1920 dikey MP4'e çevirir.

*A Python engine that renders pixel art vertical videos (Shorts) from code.*

<p align="center">
  <img src="docs/demo.gif" width="270" alt="Pinpon sahnesi, gece şehri ve maskotlu kapanış ekranı">
</p>

[Gwynbleiddev](https://www.youtube.com/@Gwynbleiddev) kanalının videoları için geliştiriliyor. Kanalın konusu oyunların perde arkası: oyun geliştirmenin gizli tarihi, motorları ve hileleri.

## Neler yapıyor?

- **Palet sistemi:** Sahneler renk değil rol ister (`main`, `accent`, `night`...). Tek parametreyle bütün video başka palete geçer.
- **Türkçe pixel yazı:** Her harf için doğru fontu seçer, altyazılar kelime kelime belirir.
- **Retro görünüm:** Bayer dither, vignette, CRT tarama çizgileri, bloklu pixel geçişleri.
- **Hazır objeler:** CRT monitör, gece şehri, ay, yıldızlar, pinpon masası, raket ve top.
- **Maskot:** Dört ifadeli 48x56 sprite ve ortak kapanış ekranı.

Her şey 270x480 tuvalde çizilir, nearest-neighbor ile 4 kat büyütülür ve FFmpeg ile 30 fps H.264 videoya dönüştürülür.

## Kurulum

1. [Python 3](https://www.python.org/downloads/)
2. [FFmpeg](https://ffmpeg.org/download.html), `PATH`'te olmalı (`ffmpeg -version` ile kontrol edebilirsin)
3. Python paketleri:

```
pip install pillow numpy fonttools
```

Fontlar repo'da hazır gelir.

## Render

Komutlar proje kökünde çalıştırılır:

```
python videos/001_rage_pingpong/video.py              # videoyu render et
python videos/001_rage_pingpong/video.py --preview    # sadece birkaç kare (PNG)
python videos/001_rage_pingpong/video.py crt_green    # başka bir paletle
python tools/styleboard.py                            # paletleri yan yana karşılaştır
python tools/banner.py                                # YouTube banner'ı
```

Paletler: `blood_coal` (varsayılan), `crt_green`, `night_synth`. Çıktılar `output/` klasörüne yazılır.

## Klasör yapısı

```
engine/    ortak motor
  pixelkit.py    paletler, yazı, dither, CRT efekti, geçişler
  props.py       tekrar kullanılan objeler
  mascot.py      maskot sprite'ı
  end_card.py    ortak kapanış ekranı
fonts/     pixel fontlar ve lisansları
videos/    her video ayrı klasörde (001_rage_pingpong/video.py)
tools/     yardımcı araçlar (styleboard.py, banner.py)
docs/      WORKFLOW.md (akış, kurallar, yol haritası), BRAND.md (görsel kimlik)
output/    render çıktıları (git'e girmez)
```

Yeni bir video için `videos/NNN_name/video.py` açılır ve motordan `from engine.props import *` ile yararlanılır. Örnek olarak 001'e bakabilirsin.

## Lisans

- Kod: [MIT](LICENSE)
- Maskot, Gwynbleiddev adı ve kanal markası MIT kapsamı dışındadır: [TRADEMARK.md](TRADEMARK.md)
- Fontlar (Pixelify Sans, Press Start 2P, Silkscreen): SIL Open Font License 1.1, ayrıntılar [fonts/OFL.txt](fonts/OFL.txt)

Videolarda adı geçen oyunlar ve markalar sahiplerine aittir. Bu proje onlarla bağlantılı değildir.
