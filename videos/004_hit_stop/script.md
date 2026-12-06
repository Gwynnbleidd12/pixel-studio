# Video 004: Vuruş Neden Sert Hissettiriyor? (hit stop)

50 sn, 120 BPM, 30 fps: 1 vuruş = 15 kare, 1 ölçü = 60 kare, 25 ölçü = 1500 kare.
Sessiz format: sesli anlatım yok; anlatım ekran yazısı + motorun müziği ve efektleri.
Görüntü ve ses tek cue listesinden (`videos/004_hit_stop/video.py` → `CUES`).
Müzik: D minör, Dm - Bb - Gm - A. Stil v2, yerleşim v2, palet blood_coal, render `--strict-safe`.
Son kare ilk kareye dikişsiz bağlanır (loop). Ekran metinleri aşağıdaki gibi, değiştirilmeden kullanılır.

Hit stop süreleri (30 fps çıktı): hafif 4, orta 6, ağır 8 kare (60 fps'te 8 / 12 / 16).
Ağır çekim sahnesindeki sayaç "oyun karesi" sayar (60 fps): 1'den 8'e.

| Ölçü · sn | Görüntü | Ekran metni | Ses |
|---|---|---|---|
| 1-2 · 0-4 | PARLAK İLK KARE, kare 0'dan dolu ve hareketli: ay ışıklı surda chibi maskot kılıçla yarasaya vuruyor. Vuruşta ikisi donuyor, beyaz flaş, yarasa titriyor, kıvılcım, ekran sarsılıyor. 2. ölçüde daha sert ikinci vuruş. | Kare 0: "Bu vuruş neden bu kadar sert hissettiriyor?" / 2. ölçü 3. vuruş: "Cevap, vuruştan sonraki o minik anda." | Müzik kare 0'dan full. Her vuruşta bas + çatırtı; donma boyunca müzik de kesilir, sonra devam eder. |
| 3-4 · 4-8 | Üstte pill_chip "DONMA: KAPALI". Aynı vuruş donmasız: kılıç geçer, yarasa hafif kayar. | "Önce donmadan vuralım." / "Değdi mi? Pek anlaşılmıyor." | Sadece ince "tık", müzik hiç durmaz. |
| 5-6 · 8-12 | pill_chip "DONMA: AÇIK" (amber). Aynı vuruş donma + titreme + flaşla. | "Şimdi aynı vuruş, ama oyun bir an donuyor." / "Fark ettin mi?" | 1 vuruş boşluk, ağır bas + çatırtı, müzik geri gelir. |
| 7-8 · 12-16 | Ağır çekim: donma karesi uzar. Sağda kare sayacı 1→8, altında "8 / 60" çubuğu. | "Yavaşlatalım: oyun 8 kare duruyor." / "Saniyenin küçücük bir parçası." | Her kare bir tık (8 tık, click_train), sonra bas açılır. |
| 9 · 16-18 | Normal hız, peş peşe iki vuruş. | "Gözün yakalamıyor ama vuruşu hissediyorsun." | Full |
| 10 · 18-20 | Donmuş kare üstünde focus_dim. | "Bunun bir adı var:" | 3. vuruştan itibaren 1 vuruş TAM SESSİZLİK. |
| 11 · 20-22 | big_title "HIT / STOP" iki satır, titreyerek yerine oturur. | "HIT STOP" / "Yani: vuruşta donma." | Dev vuruş + boşluk, müzik full girer. |
| 12-13 · 22-26 | chapter_tag 1 "İKİ TARAF". Maskot da yarasa da havada asılı kalır. | "Sadece düşman değil, sen de donuyorsun." / "Böylece vuruş ağırlık kazanıyor." | Her donmada boşluk. |
| 14-15 · 26-30 | chapter_tag 2 "GÜÇ". Hafif, orta, ağır vuruş; süre çubuğu 8 / 12 / 16 kare. | "Vuruş ne kadar güçlüyse..." / "...oyun o kadar uzun duruyor." | Ağırlaşan üç bas; boşluklar 8/12/16 karelik (ağır çekimde). |
| 16-17 · 30-34 | chapter_tag 3 "TİTREME". Yarasa önce sert, sonra giderek hafif titrer. | "Vurulan da titriyor: önce sert, sonra hafif." / "Bu, şok hissi veriyor." | Sönerek azalan titreşim sesi. |
| 18-19 · 34-38 | chapter_tag 4 "SES". Aynı vuruş önce tamamen sessiz, sonra sesli. | "Bir de ses var." / "Ses tasarımcısına göre: hissin üçte biri ses." | Önce sıfır ses; sonra aynı vuruş tam bas + çatırtı. |
| 20-21 · 38-42 | Yavaş, peş peşe vuruşlar; her donmada amber kıvılcım. | "Bir dahaki sert vuruşta dikkat et." / "O minik durmayı artık hep göreceksin." | Full |
| 22-23 · 42-46 | chapter_tag yok. Maskot shrug, ortada soru paneli. | "Sence en tok vuruş hangi oyunda?" / "Yorumlara yaz." | Soru blip'i, müzik incelir. |
| 24-25 · 46-50 | outro_window: "Gwynbleiddev" + maskot (blink → smirk). Son kare ilk kareye bağlanır. | "Oyunların perde arkası için takip et." | chime, Dm'ye çözülür, ilk ölçüye bağlanır. |

Yerleşim notları:
- 3 öğe sınırı için chapter_tag 1,5 sn görünüp kaybolur (003'teki gibi).
- 14-15'te üç çubuk aynı anda konmaz; tek çubuk sırayla 8 → 12 → 16 dolar.
- Her ekranda en fazla 1 amber kelime. 5-6'da amber pill_chip olduğu için yazı panelinde amber yok.

Uygulama notları (video.py):
- 14-15 iki kat ağır çekimde: her video karesi bir 60 fps oyun karesi; donmalar 8 / 12 / 16 video karesi.
- 7-8'de 8 oyun karesi (60 fps) 64 video karesinde gösterilir (oyun karesi başına 8 kare); her oyun karesinde bir tık.
- 16-17'de titreme 24 karede, 8 adımda söner (önce sert, sonra hafif).

**Not:** 8 / 12 / 16 kare Capcom'un örnek değerleri, videodaki oyun temsilidir.

## Kaynaklar (video açıklamasına)

- Capcom, "SF Seminar" (hit stop / block stop): https://game.capcom.com/cfn/sfv/column/131545
- Masahiro Sakurai, "Thinking About Hitstop", Famitsu Vol. 490-491, Source Gaming çevirisi (2015): https://sourcegaming.info/2015/11/11/thoughts-on-hitstop-sakurais-famitsu-column-vol-490-1/
- Masahiro Sakurai on Creating Games, "Eight Hit Stop Techniques": https://www.youtube.com/watch?v=tycbMSjDDLg (Burak açıp doğrulayacak)
- SmashWiki, "Hitlag": https://www.ssbwiki.com/Hitlag
- Kotaku Australia, Sakurai'nin kanalı ve hit stop (2022): https://www.kotaku.com.au/2022/08/masahiro-sakurais-new-youtube-channel-is-a-masterclass-in-making-video-games/
- Game Developer, "Meet Joonas Turner, Vlambeer's sound guy" (2014): https://gamedeveloper.com/business/meet-joonas-turner-vlambeer-s-sound-guy
