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
- `engine/end_card.py`: her videonun ortak kapanış ekranı (maskot + kanal adı + veda); `outro_window(title, subtitle, mascot_expression, area=SAFE)` yeniden kullanılabilir Y2K pencereli kapanış
- `engine/safe_zone.py`: güvenli alan sabiti, ölçüm kaydı ve önizleme bandı
- `engine/character.py`: maskotun tam boy hali (64x144; önden, arkadan, yandan; yürüme ve sarılma pozları)
- `engine/props.py` HUD bölümü: `hud_badge`, `chapter_tag`, `budget_bar`, `callout_label`, `key_icon`, `vector_arrow`, `hitbox_outline`, `thought_bubble`, `buffer_frame`, `x2_flash`, `fps_counter`
- `engine/sprites/`: oyun boyutu sprite'lar, karakter ızgarasından çizilir (`grid.py`). `chibi_mascot.py` (16x24, idle/run/jump/fall/land), `bat.py` (16x10 düşman)
- `engine/tiles/rampart.py`: dikişsiz 16x16 şato suru tile'ları (wall, crenel, floor) ve `draw_rampart()`
- `engine/audio/`: ses motoru, sadece numpy + stdlib. 48 kHz, 16-bit, kare başına 1600 örnek. `synth` (osilatör, zarf, filtre), `sfx` (hazır efektler), `fx` (stutter, tape_stop, drop_beat), `click_train`, `sequencer` (chiptune, D minör), `timeline` (bus'lar ve stem'ler), `cues` (görüntü ve sesin ortak olay listesi), `mux` (MP4 + ses)
- **Cue kuralı:** Sesli videolarda sahne kodu tek bir `Cues` listesi tanımlar. Ses `CUES.to_timeline(tl)` ile, görüntü `CUES.last()` / `CUES.age()` ile aynı listeden okur. Ses zamanı ayrıca elle yazılmaz.
- `tools/regression.py`: motor değişikliğinden sonra çalıştır. Video kareleri, banner, styleboard ve demo seslerinin hash'lerini `tools/regression_baseline.json` ile karşılaştırır. Bilerek değişen bir çıktıdan sonra `--update`
- `tools/audio_demo.py` (dinleme demoları, `--phone` telefon simülasyonu), `tools/hud_sheet.py`, `tools/character_sheet.py`: kontrol sayfaları → `output/`
- `videos/001_rage_pingpong/video.py`: 14 sn'lik 9:16 test Short'u. Kullanım: `python videos/001_rage_pingpong/video.py [palette]`, kareleri önizlemek için `--preview`
- `tools/styleboard.py`: aynı sahneyi tüm paletlerde çizer → `output/styleboard.png`
- `tools/banner.py`: YouTube banner'ı ve güvenli alan kontrolü → `output/branding/`
- Paletler: `blood_coal` (varsayılan), `crt_green`, `night_synth`, `rose` (kişisel videolar)
- Yeni video: `videos/NNN_isim/video.py` aç, dosyanın başında proje kökünü `sys.path`'e ekleyip `from engine.props import *` yap (001'deki gibi). Çıktıları her zaman `output_path(...)` ile yaz. Birden çok videoda işe yarayacak objeyi `engine/` içine koy.
- İsimlendirme: dosya, klasör, fonksiyon, değişken ve palet isimleri İngilizce. Yorumlar ve ekrandaki metinler Türkçe.
- **Güvenli alan kuralı:** Reels/Shorts/TikTok arayüzü üstü, altı ve sağı kapatır. En katı ölçü (Instagram Reels) esas: 1080x1920'de üst 270, alt 670, sol 65, sağ 120 px boş; 270x480 tuvalde `SAFE = (17, 68, 240, 312)`. Bütün yazı ve HUD bu kutuda. `engine/safe_zone.py`: `is_inside()`, `@tracked("ad")` ile ölçüm, `check(strict)` uyarıları, `overlay()` önizleme. Final render `--strict-safe` ile alınır, `--preview` `_safe` kopyalarını da üretir.
- Tuval 270x480, nearest-neighbor ile 4 kat büyütülüyor → 1080x1920, 30 fps, ffmpeg libx264
- Fontlar: Pixelify Sans, yalnızca 16 ve 32 boyutunda keskin çıkıyor. Press Start 2P "İ" harfini yanlış çiziyor, onu sadece rakamlarda kullan.
- Pixelify'ın bazı harfleri kötü okunuyor, elle çizilmiş glifler kullanılıyor (`pixelkit.py` → `_GLYPH_OVERRIDES`): B (16, 32), C (16), Z ve 7 (16; Z "2" ile karışıyordu). 32'deki "2" altta kapanıp "8" gibi okunuyor; video 001'in "2006" kareleri değişmesin diye global düzeltilmedi, `x2_flash` kendi 2'sini çiziyor. Başka bir harf kötü okunursa oraya ekle.
- Gereksinimler: Python 3, `pip install pillow numpy fonttools`, ffmpeg PATH'te olmalı

## Sıradaki iş
- İlk video: "GTA'nın motoru neden bir masa tenisi oyunuyla doğdu?" (RenderWare → EA, Criterion'u satın alıyor → RAGE → Table Tennis 2006 → GTA IV)
- Sonrası: docs/WORKFLOW.md içindeki yol haritası
