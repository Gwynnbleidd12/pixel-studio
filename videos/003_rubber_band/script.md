# Video 003: Arkandaki Rakibi Oyun İtiyor (rubber band yapay zekâsı)

62 sn, 120 BPM, 30 fps: 1 vuruş = 15 kare, 1 ölçü = 60 kare, 31 ölçü = 1860 kare.
Görüntü ve ses tek cue listesinden (`videos/003_rubber_band/video.py` → `CUES`).
Müzik: D minör, Dm - Bb - Gm - A. Stil v2, yerleşim v2, render `--strict-safe`.
Ekran metinleri aşağıdaki gibi, değiştirilmeden kullanılır.

| Ölçü · sn | Görüntü | Ekran metni | Ses |
|---|---|---|---|
| 1-2 · 0-4 | PARLAK İLK KARE (kare 0'dan dolu ve hareketli): coffin_kart önde, finish_line yaklaşıyor, bayraklar yanıp sönüyor. Arkadaki bat_kart amber hız çizgileriyle bir anda uçarak dibine geliyor, son saniyede geçiyor. 2. ölçünün 3. vuruşunda görüntü donuyor, bat_kart'ın arkasında gizli lastik çizgisi bir an parlıyor. | Kare 0: "Yarış oyunu oynarken hiç..." / 1. ölçü 3. vuruş: "...arkandaki bir rakip uçarak sana yetişti mi?" / 2. ölçü 3. vuruş: "Tesadüf değil." | Kare 0'da motor sesi, tizleşen engine_loop + whoosh_pass, whistle; donmada müzik kesilir, tek tick |
| 3 · 4-6 | Kamera yukarı çıkar, minimap belirir. | "Gel, yukarıdan bakalım." | whoosh, müzik incelir |
| 4-5 · 6-10 | Maskot öne geçer; aralarında ince lastik (gerginlik ~0.2). | "Diyelim ki öne geçtin." / "Aranızda görünmez bir lastik var." | hafif stretch_creak |
| 6-7 · 10-14 | Fark açıldıkça lastik gerilir (→1), bordoya döner, rakip hızlanır. | "Açıldıkça lastik geriliyor..." / "...ve rakibi sana doğru çekiyor." | stretch_creak, rakip motoru tizleşir |
| 8-9 · 14-18 | Maskot geride kalır, lastik gevşer, rakip yavaşlar. | "Geride kalınca tersi oluyor." / "Lastik gevşiyor, rakip yavaşlıyor." | boing, motor pesleşir |
| 10 · 18-20 | focus_dim, lastik titrer. | "Bunun bir adı var:" | 3. vuruştan itibaren 1 vuruş TAM SESSİZLİK |
| 11 · 20-22 | 1. vuruşta big_title "RUBBER" / "BAND" (iki satır). Altında küçük yazı. | "RUBBER BAND" (big_title) / "Türkçesi: lastik bant." | rubber_twang + bas + parıltı, müzik full girer |
| 12-13 · 22-26 | chapter_tag 1 "PATENT". patent_doc kayarak gelir, stamp "PATENT · 2007". | "Bu bir oyuncu teorisi değil." / "Nintendo 2007'de bunun patentini aldı." | stamp |
| 14-15 · 26-30 | Minimap'te rakiplerin üstünde gizli etiketler: "HEDEF: 1", "HEDEF: 2", "HEDEF: 5". | "Oyun her rakibe gizlice bir sıra biçiyor." / "Kimi birinci olacak, kimi beşinci." | her etikette blip |
| 16-17 · 30-34 | Hedefinin önündeki rakip yavaşlar, gerisindeki hızlanır; oklarla. | "Hedefin önündeyse yavaşlıyor." / "Gerisindeyse gazı köklüyor." | motor pes, sonra tiz |
| 18-19 · 34-38 | İki rakip amber çerçeveyle: "BAŞ RAKİP". | "İki rakibe hep ilk iki sıra verilir." / "Yani peşinde hep bir baş rakip var." | gerilim notası |
| 20-21 · 38-42 | chapter_tag 2 "KUTULAR". Sandıklar açılır: birinciye pebble, sonuncuya rocket. | "Mario Kart'ta kutular da sırana bakıyor." / "Öndeysen çerçöp, gerideysen roket." | chest_open, pebble'da tık, rocket'ta büyük akor |
| 22-23 · 42-46 | chapter_tag 3 "NEDEN". Tüm yarışçılar burun buruna. | "Peki neden böyle yapıyorlar?" / "Yarış son tura kadar çekişmeli kalsın diye." | müzik full |
| 24-25 · 46-50 | chapter_tag 4 "TARTIŞMA". focus_dim, lastik titrer. | "Ama oyuncular buna hile diyor." / "Need for Speed'e o kadar şikâyet geldi ki" / "stüdyo çıkıp açıklama yaptı." | müzik düşer, gergin tek nota |
| 26 · 50-52 | big_title "RUBBER BAND" tekrar belirir, silgiyle silinir, yerine "???". | "Hatta bir stüdyo, kötü ünü yüzünden" / "ona başka bir isim taktı." | eraser + rubber_twang_reverse |
| 27-28 · 52-56 | choice_panels "ADİL" / "HİLE", ortada maskot shrug. chapter_tag yok. | "Sence bu adil mi, hile mi?" / "Yorumlarda tartışalım." | soru blip'i, sessizlik + hafif pad |
| 29 · 56-58 | İntro'daki son saniye tekrar, lastik çizgisi görünür. | "Şimdi o son saniyeye bir daha bak." | intro sesleri |
| 30-31 · 58-62 | outro_window: "Gwynbleiddev" + maskot (blink, smirk). Son kare ilk kareye bağlanır (loop). | "Oyunların perde arkası için takip et." | chime, Dm'ye çözülür, ilk ölçüye bağlanır |

## Kaynaklar (video açıklamasına)

- Nintendo Co., Ltd., US Patent 7,278,913 B2, "Racing game program and video game device" (Japonya önceliği 2003, başvuru 2004, onay 2007): https://patents.google.com/patent/US7278913B2/en
  Not: patent "rubber band" terimini kullanmaz; bilgisayar kartlarına hedef sıra verip hızlarını buna göre ayarlayan mekanizma aynı prensiptir.
- Giant Bomb, "Rubber Band AI": https://giantbomb.com/wiki/Concepts/Rubber_Band_AI
- Super Mario Wiki, "Item Box": https://www.mariowiki.com/Item_Box
- Game Developer, "Rubber banding as a design requirement": https://gamedeveloper.com/design/rubber-banding-as-a-design-requirement
- Game Developer, "The Pure Advantage: Advanced Racing Game AI": https://gamedeveloper.com/design/the-pure-advantage-advanced-racing-game-ai
- AV Club, "5 Games Totally Ruined By Rubberbanding AI": https://www.avclub.com/5-games-totally-ruined-by-rubberbanding-ai
- "HEDEF: 1/2/5" ve sandık içerikleri temsilidir.
