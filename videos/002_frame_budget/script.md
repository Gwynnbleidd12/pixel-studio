# 002: Bir karenin ömrü (frame budget)

Format: sesli anlatım yok. Anlatım ekran yazısı + motorun ürettiği müzik ve efektler.
**v2: 42 sn** = intro 4 sn (2 ölçü, 240 kare) + ana video 36 sn (18 ölçü, 2160 kare, v1 ile kare
kare ve örnek örnek aynı) + outro 2 sn (1 ölçü, 120 kare) = 2520 kare. 120 BPM, **60 fps**.
1 vuruş = 30 kare, 1 ölçü = 120 kare. Çıktı: `002_frame_budget_v3.mp4` (v1 ve v2 dosyaları duruyor).

**v3 = güvenli alan yerleşimi:** ses, yazılar ve zamanlama v2 ile aynı; her yazı ve HUD öğesi Reels
güvenli kutusunda (270x480 tuvalde 17, 68, 240, 312). Oyunun zemini yukarı alındı (maskot 262-308).
v2 yerleşimi `--layout v2` ile hâlâ üretilebilir.
60 fps seçildi çünkü video "bu sahne saniyede 60 kez çiziliyor" diyor; ekrandaki sahne için de doğru olmalı.
Bu sayede "180 kare geçti" videonun kendisi için de birebir doğru (3 sn x 60).
Son kare (outro) ilk kareye (intro) bağlanır: müzik Dm'den Dm'ye kesintisiz döner. Ana bölümde ve
intro'da sağ altta "@Gwynbleiddev".

## Sahne: mini oyun
Gece, dolunay, şato surları. Chibi maskot sur üstünde sağa koşuyor, yarasa üstüne dalıyor,
maskot zıplıyor. 0-4 sn ve 30-36 sn bu sahne gerçek hızda oynar (aynı döngü, loop için
birebir aynı başlangıç).

## INTRO (0-4 sn, v2)
- Görüntü: aynı mini oyun. Oyun 3 kez takılır: 0,50 / 1,70 / 2,90 sn'de 12 / 16 / 20 kare donar,
  sonra gerçek zamandaki yerine sıçrar (atlanan hareket, atlanan efekt sesleri çalmaz).
  Sağ altta FPS sayacı: normalde 60, takılmada 12 ve bordo.
- Yazı (ilk kareden, 32 punto): **Oyunlar neden takılır?** ("takılır?" amber)
- 1. ölçünün 3. vuruşunda (1,0 sn), 16 punto: **Hiç düşündün mü?**
- Ses: ilk kareden müzik, thin (kick + dörtnala bas), Dm → A. Her takılmada stutter + drop_beat +
  glitch. 4. sn'de ana videonun ilk vuruşunda (Dm) müzik full girer.

## OUTRO (40-42 sn, v2)
- Görüntü: oyun arkada Bayer dither ile kararır (en fazla %75, sadece palet renkleri).
  Ortada Y2K pencere (`outro_window`) pixel_wipe ile açılır: "Gwynbleiddev" (32). Altında v3 maskot
  büstü: önce blink, sonra smirk. En altta (16): **Oyunların perde arkası için takip et.**
  ("takip et." amber)
- Ses: pencere açılırken `chime`. Müzik A'dan Dm'ye çözülür (kick, bas, yarım ölçü arpej).

## Zaman çizelgesi (ana bölüm; v2'de hepsi +4 sn)
Dondurulan kare 12 sn ekranda kalır (16,7 ms → 12 sn = 720 kat yavaş). Donma anı maskotun zıpladığı kare; video zıplamayla açılır.

| Ölçü | sn | Bölüm | Ekran yazısı | Ses |
|---|---|---|---|---|
| 1-2 | 0-4 | HOOK | Bu sahne saniyede 60 kez baştan çiziliyor. | müzik full, jump + wing_flap, 60 tık/sn uğultu (ticks, düşük) |
| 3 | 4-6 | DONDUR | Tek bir kareyi açalım. / Süre: 16,7 milisaniye. | tape_stop, müzik thin (kick + vuruş başına tik) |
| 4 | 6-8 | 1 GİRDİ | Hangi tuşa basıldı? | tik + key_click |
| 5-6 | 8-12 | 2 GÜNCELLE | Fizik. Çarpışma. Düşman kararı. | blip, hitbox_beep, wing_flap |
| 7-8 | 12-16 | 3 ÇİZ | Arkadan öne, katman katman. / Ama ekranda değil, gizli bir tuvalde. | her katmanda layer_note, Dm arpeji yukarı |
| 9 | 16-18 | 4 GÖSTER | Bitince iki tuval yer değiştirir. | buffer_swap |
| 10-11 | 18-22 | TWIST | Süre biterse? / Ekran eski kareyi tekrar gösterir. / Buna takılma diyoruz. | müzik break: stutter + drop_beat + glitch |
| 12-15 | 22-30 | HIZLAN | Sonra döngü baştan başlar. / Ve yine. / Saniyede 60 kez. / Bu hızda tıklar sese dönüşür. | build (hihat her ölçüde 2x), click_train 2 → 60 tık/sn, x2_riser. Rozet: 120 → 60 → 30 → 15 KAT YAVAŞ (ölçü başına 1/2/4/8 döngü) |
| 16-17 | 30-34 | GERÇEK HIZ | Bu yazı 3 saniyedir ekranda. / 180 kare geçti. (ikinci satır ilkinden tam 3 sn = 180 kare sonra) | müzik full |
| 18 | 34-36 | LOOP | (yazı yok) | müzik ilk ölçüye bağlanır |

Akor ilerlemesi (ölçü başına): Dm Bb Gm A | Dm Bb Dm Dm | A | Bb Gm | A A A A | Dm Bb A → (başa) Dm.
Ölçü 7-8 Dm'de tutulur ki katman notaları (D F A D F A D) akorla çatışmasın; ölçü 18'deki A, başa
sarınca Dm'ye çözülür.

## Kaynaklar (açıklamaya)
- Robert Nystrom, *Game Programming Patterns*: "Game Loop" ve "Double Buffer" bölümleri (gameprogrammingpatterns.com)
- Unity, "Frame rate explained" (unity.com/blog/frame-rate-in-video-games-explained)
- Unity, "Best practices for profiling game performance"
- Cornell CS3152, Lecture 9 "Game Loop" slaytları

Not: Süre çubuğu dilimleri temsilidir, gerçek ms değeri iddia etmez.
