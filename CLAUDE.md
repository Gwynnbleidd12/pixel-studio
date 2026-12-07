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
- `engine/style.py` (stil sürümü, `STYLE_V2`), `engine/easing.py` (hareket eğrileri, `tween`), `engine/ui_v2.py` (v2 paneller, hap etiketler, dither giriş/çıkış, odak karartma, `dither_crossfade`); şablon `videos/_template/video.py`
- `engine/safe_zone.py`: güvenli alan, yerleşim bantları, ölçüm kaydı (taşma + 4 px çakışma kontrolü), önizleme bandı; `tools/safe_check.py` dosya yazmadan ölçer
- `engine/character.py`: maskotun tam boy hali (64x144; önden, arkadan, yandan; yürüme ve sarılma pozları)
- `engine/props.py` HUD bölümü: `hud_badge`, `chapter_tag`, `budget_bar`, `callout_label`, `key_icon`, `vector_arrow`, `hitbox_outline`, `thought_bubble`, `buffer_frame`, `x2_flash`, `fps_counter`
- `engine/sprites/`: oyun boyutu sprite'lar, karakter ızgarasından çizilir (`grid.py`). `chibi_mascot.py` (16x24, idle/run/jump/fall/land), `bat.py` (16x10 düşman)
- `engine/sprites/chibi_mascot.py` saldırı pozu: `"attack"` (3 kare: hazırlık, savurma, takip) + `draw_attack(img, p, x, y, phase)` (eldeki kılıçla); `engine/sprites/sword.py` (4 yön, tutma noktası), `engine/sprites/hit_spark.py` (4 karelik kıvılcım, `amber=True` seçeneği)
- `engine/sprites/knight_mascot.py`: video 004'ün vampir şövalye maskotu (22x44; idle, blink, attack 3 kare; `draw_knight_attack`, `draw_knight_idle_sword`). Oyun ölçeği 2x (tuvalde 88 px)
- `engine/sprites/sword.py` `draw_greatsword`: lanetli iki el kılıcı (çelik bıçak, kırmızı damarlar, 4 yön; `greatsword.py` geriye uyumluluk için ona yönlendirir). `engine/sprites/zombie.py`: zayıf, insan siluetli zombi düşman (20x40, tuval 24x42; idle, hit/geriye savrulma, recover, sabit `HITBOX`, `zombie_pose`). `engine/sprites/impact_ring.py`: ete vuruşun darbe halkası (4 kare: flaş noktası, ince halka + parçacık; hedefi örtmez); `hit_spark.draw_glint`: küçük metal parıltısı. `sfx.hit_impact(weight, material="flesh")` ve `hit_cue(..., material="flesh")`: ete vuruş sesi. Kontrol sayfası: `tools/zombie_sheet.py`
- `engine/hit_stop.py`: vuruşta donma. `hit_cue(frame, weight)` cue'su (ses: `sfx.hit_impact`, müzik susması `data["mute"]`), `HitStop.from_cues(CUES)` → `game_frame` (oyun saati donmada durur), `shake` (sadece çizim; hitbox sabit), `screen`, `flash`; `flash_sprite`, `impact_flash`, `duration_bar`, `frame_counter`. Süreler 30 fps'te hafif 4, orta 6, ağır 8 kare
- `engine/audio/timeline.py` `mute(frame, frames, buses)`: aralıkta bus susturma; cue'da `mute=N` aynı işi yapar
- Font (stil v2): `pixelkit` v2'de dar "r" glifi ve geniş kelime boşluğu (`v2_space`: 16'da 6, 32'de 12 px); v1 değişmez. Karşılaştırma: `python tools/font_compare.py`
- `tools/cover.py videos/NNN/video.py`: videonun `COVER_TITLE`'ıyla kapak (`NNN_cover.png` 1080x1920 + `_4k`); `tools/hit_sheet.py`: 004 kontrol sayfası
- `engine/render3d/`: doğrudan pixel 3D (düşük çözünürlük, sadece palet rengi, AA yok). `Scene3D` ile 2D tuvalin bir bölgesine şeffaf çizim; zaman tutmaz, açı/kamera her karede dışarıdan. Zemin `is_ground=True`. Rampalar `shading.RAMPS` (`blood`, `stone` onaylı; `chrome` geçici). Hareketli kamera için izometrik/ortografik + `snap=True`; perspektifte kamera sabit, obje döner. Testler `python tests/test_render3d.py`, kontrol görselleri `python tools/render3d_checks.py`, ayrıntı `docs/RENDER3D.md`
- `engine/tiles/rampart.py`: dikişsiz 16x16 şato suru tile'ları (wall, crenel, floor) ve `draw_rampart()`
- `engine/audio/`: ses motoru, sadece numpy + stdlib. 48 kHz, 16-bit, kare başına 1600 örnek. `synth` (osilatör, zarf, filtre), `sfx` (hazır efektler), `fx` (stutter, tape_stop, drop_beat), `click_train`, `sequencer` (chiptune, D minör; `key`/`mode` ile başka ton, metal seviyeleri `half`/`straight`/`pad`), `instruments` (chug, choir_pad, bell, lead, impact, tremolo), `timeline` (bus'lar ve stem'ler), `cues` (görüntü ve sesin ortak olay listesi), `mux` (MP4 + ses)
- **Cue kuralı:** Sesli videolarda sahne kodu tek bir `Cues` listesi tanımlar. Ses `CUES.to_timeline(tl)` ile, görüntü `CUES.last()` / `CUES.age()` ile aynı listeden okur. Ses zamanı ayrıca elle yazılmaz.
- `tools/regression.py`: motor değişikliğinden sonra çalıştır. Video kareleri, banner, styleboard ve demo seslerinin hash'lerini `tools/regression_baseline.json` ile karşılaştırır. Bilerek değişen bir çıktıdan sonra `--update`
- `tools/audio_demo.py` (dinleme demoları, `--phone` telefon simülasyonu), `tools/hud_sheet.py`, `tools/character_sheet.py`: kontrol sayfaları → `output/`
- `videos/001_rage_pingpong/video.py`: 14 sn'lik 9:16 test Short'u. Kullanım: `python videos/001_rage_pingpong/video.py [palette]`, kareleri önizlemek için `--preview`
- `tools/styleboard.py`: aynı sahneyi tüm paletlerde çizer → `output/styleboard.png`
- `tools/style_board.py`: stil v1/v2 karşılaştırması → `output/styleboards/panels.png` ve `motion_demo.mp4`
- `tools/banner.py`: YouTube banner'ı ve güvenli alan kontrolü → `output/branding/`
- Paletler: `blood_coal` (varsayılan), `crt_green`, `night_synth`, `rose` (kişisel videolar)
- Yeni video: `videos/NNN_isim/video.py` aç, dosyanın başında proje kökünü `sys.path`'e ekleyip `from engine.props import *` yap (001'deki gibi). Çıktıları her zaman `output_path(...)` ile yaz. Birden çok videoda işe yarayacak objeyi `engine/` içine koy.
- İsimlendirme: dosya, klasör, fonksiyon, değişken ve palet isimleri İngilizce. Yorumlar ve ekrandaki metinler Türkçe.
- **Görsel stil (v2):** Yeni videolar style='v2' kullanır; eski videoların style'ı değiştirilmez. `style.use("v2")` + `safe_zone.use_layout("v2")` + `safe_zone.set_accent(p["accent"])`; başlangıç noktası `videos/_template/video.py`. Ayarlar tek yerde: `engine/style.py` → `STYLE_V2`; parçalar `engine/ui_v2.py`, eğriler `engine/easing.py`. Düzen kuralları (v2, `--strict-safe` ile hata): aynı anda en fazla 3 yazı/HUD öğesi; yerleşik öğeler (rozet, bölüm etiketi, fps, yazı kutusu, budget_bar) bant içinde 8 px ızgarada; ekranda en fazla 1 amber vurgu. 001 ve 002 `style.use("v1")` ile kalır.
- **Ekran metni dili:** Türkçe, basit ve anlaşılır. Günlük kelimeler; teknik terim ya hiç kullanılmaz ya da ekranda tek cümleyle açıklanır (örn. 'arka tampon' yerine 'gizli tuval'). Herkesin bildiği kısaltmalar (FPS) kalabilir. Her ekranda tek fikir, en fazla ~8 kelime; 40-50 sn için toplam ~80-110 kelime. Bu kural ekran yazıları, etiketler ve rozetler için geçerli; kod isimleri İngilizce kalır.
- **Güvenli alan ve yerleşim (003'ten itibaren):** Reels/Shorts/TikTok arayüzü üstü, altı ve sağı kapatır; en katı ölçü (Instagram Reels) esas. 1080x1920'de üst 270, alt 670, sol 65, sağ 120 px boş; 270x480 tuvalde `SAFE = (17, 68, 240, 312)`. Bantlar: `TOP_BAND` y 68-130 (hud_badge sol üst + yazı kutusu altında), `MID_BAND` y 130-275 (sahne öğeleri, şemalar, budget_bar, oklar, etiketler), `BOTTOM_BAND` y 280-312 (chapter_tag solda, fps_counter sağda, x <= 240). Yeni video `safe_zone.use_layout("v2")` çağırır; HUD fonksiyonları xy verilmezse konumu bantlardan alır (belirtmeyen video "v1", eski konumlar). İki yazı/HUD öğesi arasında en az 4 tuval pikseli boşluk. İstisna: @Gwynbleiddev filigranı güvenli alanın dışında, en altta durabilir; kontrolden muaf. Yeni videolar her zaman `--strict-safe` ile render edilir (taşma ya da çakışma = hata). `--preview` `_safe` kopyaları üretir (kutu, bant sınırları, kapalı alanlar). Dosya yazmadan ölçüm: `python tools/safe_check.py videos/NNN/video.py`. 001 ve 002'ye dokunulmaz.
- Tuval 270x480, nearest-neighbor ile 4 kat büyütülüyor → 1080x1920, 30 fps, ffmpeg libx264
- Fontlar: Pixelify Sans, yalnızca 16 ve 32 boyutunda keskin çıkıyor. Press Start 2P "İ" harfini yanlış çiziyor, onu sadece rakamlarda kullan.
- Pixelify'ın bazı harfleri kötü okunuyor, elle çizilmiş glifler kullanılıyor (`pixelkit.py` → `_GLYPH_OVERRIDES`): B (16, 32), C (16), Z ve 7 (16; Z "2" ile karışıyordu). 32'deki "2" altta kapanıp "8" gibi okunuyor; video 001'in "2006" kareleri değişmesin diye global düzeltilmedi, `x2_flash` kendi 2'sini çiziyor. Başka bir harf kötü okunursa oraya ekle.
- Gereksinimler: Python 3, `pip install pillow numpy fonttools`, ffmpeg PATH'te olmalı

## Sıradaki iş
- İlk video: "GTA'nın motoru neden bir masa tenisi oyunuyla doğdu?" (RenderWare → EA, Criterion'u satın alıyor → RAGE → Table Tennis 2006 → GTA IV)
- Sonrası: docs/WORKFLOW.md içindeki yol haritası
