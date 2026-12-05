# 002: Bir karenin ömrü (frame budget)

Format: sesli anlatım yok. Anlatım ekran yazısı + motorun ürettiği müzik ve efektler.
36 sn, 120 BPM, **60 fps**. 1 vuruş = 30 kare, 1 ölçü = 120 kare, 18 ölçü = 2160 kare.
60 fps seçildi çünkü video "bu sahne saniyede 60 kez çiziliyor" diyor; ekrandaki sahne için de doğru olmalı.
Bu sayede "180 kare geçti" videonun kendisi için de birebir doğru (3 sn x 60).
Son kare ilk kareye kesintisiz bağlanır (loop). Kapanış ekranı yok, sağ altta "@Gwynbleiddev".

## Sahne: mini oyun
Gece, dolunay, şato surları. Chibi maskot sur üstünde sağa koşuyor, yarasa üstüne dalıyor,
maskot zıplıyor. 0-4 sn ve 30-36 sn bu sahne gerçek hızda oynar (aynı döngü, loop için
birebir aynı başlangıç).

## Zaman çizelgesi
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
