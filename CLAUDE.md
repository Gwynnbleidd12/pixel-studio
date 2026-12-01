# Gwynbleiddev pixel kanal projesi

Her oturumda önce şunları oku:
- @docs/WORKFLOW.md: video akışı, motor kuralları, yol haritası
- @docs/BRAND.md: görsel kimlik. Görsel bir karar vermeden önce mutlaka oku
- @PERSONAL.md: kişisel çalışma kuralları (yalnızca yerelde bulunur, repo'da yoktur)

## Ne bu?
YouTube/Instagram kanalı @Gwynbleiddev için pixel art videolar üreten kod.
Kanal konusu: oyunların perde arkası, yani oyun geliştirmenin gizli tarihi, motorları ve hileleri.
Bu repo pixel animasyon sahnelerini, altyazı animasyonlarını ve geçişleri MP4 olarak üretir. Ses, müzik ve son kurgu repo dışında yapılır.
Her bilgi gerçek bir kaynağa dayanmalı ve kaynak videonun açıklamasına konmalı.

## Teknik yapı
```
engine/    ortak motor: pixelkit.py, props.py, mascot.py, end_card.py
fonts/     pixel fontlar
videos/    her video ayrı klasörde: 001_rage_pingpong/video.py, 002_...
tools/     yardımcı araçlar: styleboard.py, banner.py
docs/      WORKFLOW.md (kurallar, akış, yol haritası), BRAND.md (görsel kimlik)
output/    tüm render çıktıları (.gitignore'da, GitHub'a gitmez)
```
- `engine/pixelkit.py`: paletler, pixel font çizimi (Türkçe karakterler için latin + latin-ext fontlarından glif seçer), dither, vignette, upscale, CRT bitişi, pixel_wipe geçişi, `output_path()`
- `engine/props.py`: tekrar kullanılan objeler (CRT monitör, şehir siluyeti, ay, yıldızlar, pinpon masası, raket, top, Y2K penceresi, şato, korkuluk)
- `engine/mascot.py`: maskot sprite'ı (48x56, idle/talk/blink/smirk). `draw_mascot(img, p, x, y, expression, scale)`; renkler palet rollerinden gelir
- `engine/end_card.py`: her videonun ortak kapanış ekranı (maskot + kanal adı + veda)
- `videos/001_rage_pingpong/video.py`: 14 sn'lik 9:16 test Short'u. Kullanım: `python videos/001_rage_pingpong/video.py [palette]`, kareleri önizlemek için `--preview`
- `tools/styleboard.py`: aynı sahneyi tüm paletlerde çizer → `output/styleboard.png`
- `tools/banner.py`: YouTube banner'ı ve güvenli alan kontrolü → `output/branding/`
- Paletler: `blood_coal` (varsayılan), `crt_green`, `night_synth`
- Yeni video: `videos/NNN_isim/video.py` aç, dosyanın başında proje kökünü `sys.path`'e ekleyip `from engine.props import *` yap (001'deki gibi). Çıktıları her zaman `output_path(...)` ile yaz. Birden çok videoda işe yarayacak objeyi `engine/` içine koy.
- İsimlendirme: dosya, klasör, fonksiyon, değişken ve palet isimleri İngilizce. Yorumlar ve ekrandaki metinler Türkçe.
- Tuval 270x480, nearest-neighbor ile 4 kat büyütülüyor → 1080x1920, 30 fps, ffmpeg libx264
- Fontlar: Pixelify Sans, yalnızca 16 ve 32 boyutunda keskin çıkıyor. Press Start 2P "İ" harfini yanlış çiziyor, onu sadece rakamlarda kullan.
- Pixelify'ın "B" harfi "G" gibi okunduğu için 16 ve 32 boyutlarında elle çizilmiş glif kullanılıyor (`pixelkit.py` → `_GLYPH_OVERRIDES`). Başka bir harf kötü okunursa oraya ekle.
- Gereksinimler: Python 3, `pip install pillow numpy fonttools`, ffmpeg PATH'te olmalı

## Sıradaki iş
- İlk video: "GTA'nın motoru neden bir masa tenisi oyunuyla doğdu?" (RenderWare → EA, Criterion'u satın alıyor → RAGE → Table Tennis 2006 → GTA IV)
- Sonrası: docs/WORKFLOW.md içindeki yol haritası
