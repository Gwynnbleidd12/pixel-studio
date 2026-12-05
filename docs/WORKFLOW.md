# Gwynbleiddev Studio: Workflow

Bu dosya, stüdyonun nasıl çalıştığını anlatır.

## Bir videonun yolculuğu (9 adım)

1. **Konu seç.** Tek cümlelik konu ve hook yazılır.
2. **Araştır ve kaynakla.** Kaynağı olmayan bilgi videoya girmez.
3. **Senaryo yaz.** Hook → bilgi → twist → gerçek → meme punchline. Süre 30-50 saniye.
4. **Sesi kaydet.** Önce ses, sonra animasyon.
5. **Sahne listesi ve zamanlama.** Zamanlar ses kaydından alınır.
6. **Animasyonu render et.** Çıktı `output/` klasörüne gider.
7. **Kurgu.** Ses, müzik ve memeler eklenir. Memeler pixel tarzında yeniden çizilir.
8. **Yayınla.** Aynı Short YouTube, Instagram ve TikTok'a yüklenir. Kaynaklar açıklamaya yazılır.
9. **Sonuçlara bak.** 48 saat sonra izlenme, ortalama izleme yüzdesi ve abone sayısı kontrol edilir.

## Görsel kimlik

Gothic Y2K: vampir/gotik tema (bordo palet, dolunay, maskot) + 2000'ler PS2 dönemi estetiği. Ayrıntılar ve maskot kuralları BRAND.md'de. Görsel bir karar verilmeden önce BRAND.md okunur.

## Motor kuralları

- **Her video motoru büyütür.** Her yeni video, `engine/` içine en az bir yeniden kullanılabilir obje, efekt ya da geçiş ekler. Videoya özel kod `videos/NNN_name/` içinde kalır.
- **Palet:** `blood_coal` ana palet (vampir teması). Yeni renk gerekiyorsa palete eklenir, sahneye gömülmez.
- **Fontlar:** Pixelify Sans yalnızca 16 ve 32 boyutlarında. Türkçe karakter ve B glyph override'ı korunur.
- **Telif:** Gerçek oyun ya da stüdyo logosu, karakteri veya ekran görüntüsü çizilmez. Anlatım siluet ve atmosferle yapılır. 2000'lerin Sony/PlayStation estetiğinden ilham alınabilir ama logo ve açılış ekranı kopyalanmaz.
- **Test:** Motor değişikliğinden sonra mevcut videolar render edilir. Değişmemesi gereken karelerin aynı kaldığı hash karşılaştırmasıyla kontrol edilir.
- **Güvenli alan:** Reels/Shorts/TikTok arayüzü videonun üstünü, altını ve sağını kapatır. En katı ölçü (Instagram Reels) bütün videolarda geçerli: 1080x1920 çıktıda üst 270, alt 670, sol 65, sağ 120 piksel boş. 270x480 tuvalde güvenli kutu `SAFE = (17, 68, 240, 312)` (`engine/safe_zone.py`). Her yazı ve HUD öğesi bu kutunun içinde olur; dışında sadece arka plan kalabilir. Yazı/HUD çizen fonksiyonlar `@tracked` ile ölçülür, render sonunda taşan öğe UYARI olarak yazılır; final render `--strict-safe` ile alınır. `--preview` her karenin `_safe` kopyasını da üretir.
- **Çıktı:** MP4 1080x1920, 30 fps, H.264. Windows uyumluluğu için `-profile:v high -level 4.1 -movflags +faststart` kullanılır.
- **İsimlendirme:** Kod, dosya, klasör, fonksiyon, değişken ve palet isimleri İngilizce. Açıklamalar ve ekranda görünen yazılar Türkçe.

## Yol haritası (öncelik sırası)

1. **GitHub'da public repo:** README (ne yapar, kurulum, örnek GIF), MIT LICENSE ve fontlar için OFL notu.
2. **Senaryo dosyası sistemi:** Video, YAML/JSON bir senaryo dosyasıyla tanımlanır. Kod sadece yeni obje gerektiğinde yazılır.
3. **Kapanış ekranı ve marka:** Kapanış ekranı ✅ (`engine/end_card.py`). YouTube banner'ı ✅ (`tools/banner.py`).
4. **Palete ay ışığı mavisi:** `blood_coal` paletine `night` ve `moon` tonları eklendi ✅ (BRAND.md).
5. **Maskot sprite sistemi:** 48x56 px sprite ve dört ifade (idle, talk, blink, smirk) ✅ (`engine/mascot.py`). Kalan: yeni tepki animasyonları (BRAND.md).
6. **Ses senkronu:** Whisper ile kelime zamanları çıkarılır ve altyazılar sese kilitlenir.
7. **Y2K / PS2 esintili intro ve geçiş paketi.**
