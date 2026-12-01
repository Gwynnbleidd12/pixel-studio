# Gwynbleiddev: Brand & Visual Identity

## Konsept: Gothic Y2K

Kanalın görsel kimliği iki şeyin birleşimi:

1. **Vampir / gotik:** Gece, dolunay, şato silüetleri, bordo pelerin, solgun ten, siyah. Paletin bordo-siyah olmasının sebebi bu vampir teması.
2. **Y2K / 2000'ler estetiği:** PS2 dönemi Sony reklamları ve arayüzleri. Boşlukta süzülen ışıklı küpler, krom ve parlak yüzeyler, lens flare, derin lacivert boşluk, gizemli ve "fütüristik" teknoloji havası, CRT ekranlar.

Kısacası: **2000'lerin konsol reklamı, ama bir vampirin şatosunda geçiyor.**

## Maskot

- **Referans portre:** Uzun siyah saçlı, solgun tenli, sivri kulaklı, yüksek yakalı bordo pelerinli bir vampir-elf. Arka planda dolunay, gece göğü ve şato korkuluğu var. Profil fotoğrafında ve banner'da kullanılır. Sprite bu portreyle bağdaştırılabilir kalmalı.
- **Rolü:** Kanalın anlatıcısı ve yüzü. Videolarda küçük bir sprite olarak görünür, konuşur ve tepki verir. Kapanış ekranında ve thumbnail'lerde de yer alır.
- **Onaylı sprite (v3, `engine/mascot.py`):** 48x56 px, önden görünüm, tutarlı ızgara, dış kontur otomatik.
  - Küçük kafa, saç hacmi abartısız
  - Uzun sivri kulaklar saçın arkasında kalır, sadece uçları görünür
  - Kâkülde beyaz bir tutam
  - Amber gözler (palet `accent` rengi)
  - Yüksek, sivri bordo yaka
  - Pelerinde amber bir cursor rozeti ("vampir ama geliştirici")
- **İfade kareleri:** idle, talk (dişler görünür), blink, smirk. Sonradan eklenecekler: pelerin dalgalanması, kaş kaldırma, yüz avuçlama.
- **Değişiklik kuralı:** Sprite'ta her seferinde tek bir şey değiştirilir ve önce/sonra karşılaştırması gösterilir.
- **Telif kuralı:** Başka oyunların karakter tasarımları, logoları ve görselleri kullanılmaz. Beyaz tutam, amber gözler ve cursor rozeti maskotun kendine ait imzalarıdır, korunur.
- **Y2K detayı:** Maskot konuşurken yanında Y2K tarzı küçük bir arayüz penceresi (krom başlık çubuğu, üç düğme) belirebilir.

## Palet

Ana palet `blood_coal`: bordo, siyah, kahve, kemik ve amber vurgu.

**Ay ışığı mavisi.** Maskot görselindeki gece göğü lacivert ve soğuk mavi tonlarında. Gece sahneleri ve Y2K "boşluk" arka planları için palette iki soğuk ton var:
- `night` (`#121a2b`): koyu lacivert (gökyüzü, Y2K boşluğu)
- `moon` (`#a9bdd6`): soluk mavi-beyaz (ay, krom parlaması, soğuk ışık)

Maskotun ten, saç ve kumaş tonları `pixelkit.py` içindeki `CHARACTER` rollerinde tutulur ve palete göre değişmez. Pelerin, göz ve rozet palet rollerinden gelir.

Sıcak bordo (vampir) ile soğuk lacivert (gece/Y2K) arasındaki kontrast kanalın imzası olur.

## Tipografi

- Pixelify Sans, sadece 16 ve 32 boyutlarında. Türkçe karakterler ve B glyph override'ı korunur.
- Y2K başlıkları için (intro, seri adı) krom ya da metalik efektli pixel yazı. Gradyan yerine dither ile yapılır.

## Sahne dili

- **Intro / geçiş:** PS2 esintili. Lacivert boşluk, süzülen ışıklı küpler ya da kuleler, yavaş kamera hareketi. Sony ya da PlayStation'ın logosu, sesi ve açılış ekranı birebir kopyalanmaz, sadece o his alınır.
- **Anlatım sahneleri:** Gece, dolunay, şato silüeti ve şehir. Bilgiyi CRT ekranlar ve pixel objeler taşır.
- **Altyazı:** Kelime kelime belirir. Vurgulanan kelime amber renkte.
- **Kapanış:** Maskot + "Gwynbleiddev" + "Gününüz güzel geçsin".

## Yasaklar

- Gerçek oyun, stüdyo ya da konsol logoları, karakterleri ve ekran görüntüleri kullanılmaz.
- Memeler pixel tarzında yeniden çizilir, ham telifli kare kullanılmaz.
- Palet dışına çıkılmaz. Yeni renk gerekiyorsa önce palete eklenir.
