# render3d: doğrudan pixel 3D

`engine/render3d/`, 3D sahneleri pixel-studio'nun 2D motoruyla aynı kurallarla çizer: 270x480 tuval, sadece palet renkleri, anti-aliasing yok. Sahne yüksek çözünürlükte çizilip sonradan pikselleştirilmez; en baştan küçük tuvale, piksel piksel çizilir. Böylece 3D kareler 2D videolarla aynı görünür ve aynı x4 büyütme, dither ve CRT bitişinden geçer.

Mevcut 2D kod, objeler, ses ve videolar bu modülden etkilenmez. Yeni bağımlılık yok: sadece numpy ve Pillow. Testler `tests/test_render3d.py` içinde (`python tests/test_render3d.py` ya da pytest).

**Koordinat kuralı (bütün aşamalar):** x sağa, y yukarı, z ileri (kameranın baktığı yön). Kameranın önündeki noktanın z'si pozitiftir. Ekranda (0,0) sol üst köşedir ve y aşağı doğru artar.


## Dosyalar

| Dosya | Ne yapar |
|---|---|
| `math3d.py` | Döndürme, kaydırma, `look_at`, perspektif ve ortografik projeksiyon. Ekran koordinatı tamsayı, y aşağı. |
| `camera.py` | `Camera`: eye, target, mode, focal / scale, `isometric()` (2:1), `move()`, pixel snapping (çapa). |
| `mesh.py` | `Mesh` (köşe, üçgen, kenar); küp, piramit, düzlem, küre; `.obj` okuma; tel kafes. Yüzler hep dışa bakar. |
| `raster.py` | Dolu üçgen (barycentric), z-buffer, arka yüz eleme, near kuralı, `RenderTarget` (color / depth / object_id). |
| `shading.py` | Yüz başına ışık → palet rampası; varsayılan en yakın basamak (düz), istenirse Bayer dither. |
| `outline.py` | Obje kenarına 1 px kontur; değen objelerde çizgi büyük id'ye. |
| `scene3d.py` | `Scene3D`: objeler + ışık + kamera; mevcut Pillow tuvaline şeffaf çizim; id'leri kendisi verir. |

## Kısa kullanım

```python
from engine.render3d.camera import Camera
from engine.render3d.math3d import compose, translate, rotate_y
from engine.render3d.mesh import make_cube, make_plane
from engine.render3d.scene3d import Scene3D

scene = Scene3D(Camera.isometric(scale=18, center=(118, 120), snap=True))
scene.add("ground", make_plane(6, 6), ramp="stone", is_ground=True)
scene.add("cube", make_cube(2), translate([0, 1, 0]), ramp="blood")

def frame(f):                                              # f: kare numarası
    img = background(f)                                    # 2D gök, dither, şato...
    # zaman video kodunda, Scene3D'de değil. ipx=False: açı piksele yuvarlanmasın!
    angle = tween(f, 0, 120, 0.0, 6.283, ease="linear", ipx=False)
    scene.render(img, box=(17, 100, 254, 340), p=p,
                 transforms={"cube": compose(translate([0, 1, 0]), rotate_y(angle))})
    draw_mascot(img, p, x, y, "talk")                      # 2D önde
    return img
```

`render` sadece 3D'nin boyadığı piksellere yazar; geri kalan her piksel olduğu gibi kalır. Kameranın `center`'ı kutunun içindeki koordinattır. Yazı ve HUD güvenli kutuda (x 17-240, y 68-312) kalır; 3D sahne arka plan olduğu için kutunun dışına taşabilir.

## Kullanım önerileri

- **Hareketli kamera → ortografik / izometrik.** Snapping ortografikte kesindir: her kare bir öncekinin tam piksel kaydırmasıdır, kenarlar titremez.
- **Perspektifte kamerayı sabit tut, objeyi döndür.** Perspektifte snapping sadece çapa derinliğinde kesin; kamera kayarsa yakın ve uzak kenarlar farklı hızda kayıp biraz titrer.
- **Zemini `is_ground=True` ile ekle.** Değen objelerde kontur zeminin değil üstteki objenin kenarında kalır.
- **Kare süresi (bu laptop, 270x480):** tek küp ~3 ms, 480 üçgenlik küre ~18 ms. 1500 karelik bir videoda küre sahnesi ~30 sn ekler.

## Sözlük

- **Projeksiyon:** 3D noktayı ekrandaki piksele çevirmek. Perspektifte `x * focal / z`: uzak olan küçük görünür.
- **Ortografik:** Mesafenin boyutu değiştirmediği projeksiyon. İzometrik ve 2.5D sahneler bununla çizilir.
- **Normal:** Yüzün dışa bakan oku. Işık ve arka yüz eleme bu oka bakar.
- **z-buffer:** Her pikselin o ana kadar gördüğü en yakın derinlik. Daha uzaktaki üçgen o pikselin üstüne yazamaz; çizim sırası önemsiz olur.
- **Rampa:** Koyudan parlağa sıralı palet rolleri. Işık değeri (0-1) rampada bir basamağa düşer.
- **Outline (kontur):** Obje kenarına ve objeler arasına basılan 1 piksellik çizgi.
- **Pixel snapping:** Kamera kayarken sahneyi tam piksel adımlarla kaydırmak. Böylece kenarların merdiveni karede kaynamaz.

## Bilinen sınırlamalar

- **Near kırpma yok:** Köşelerinden biri kameranın arkasında olan üçgen tamamen atlanır. Kamera bir objeye çok yaklaşırsa ya da içinden geçerse parçalar bir anda kaybolur. Büyük zeminleri küçük parçalara böl.
- **Perspektif snapping kısmi:** Sadece çapa derinliğindeki noktalar tam oturur (paralaks).
- **Flat shading'de basamak atlaması:** Dönen bir objede yüzün rengi basamak sınırını geçtiği karede tek seferde değişir (küp y ekseninde dönerken her 90°'de bir). Videoda denenecek.
- **`chrome` rampası geçici:** light ve glow sıcak; palette soğuk beyaz yok.
- **Kontur `bg1` arka planda zayıf:** `bg0` ile `bg1` çok yakın renkler. `outline_color` ile değiştirilebilir (`09_outline_color.png`).
- **Doku (texture), gölge düşürme, yumuşak (smooth) gölgelendirme yok.**

---

# Geliştirme günlüğü (aşama aşama)

---

## Aşama 1: Matematik (`math3d.py`)

**`engine/render3d/math3d.py`** 3D'nin hesap kısmı: bir noktayı döndürmek, kameraya göre yazmak ve ekrana düşürmek. `rotate_x`, `rotate_y`, `rotate_z` 3x3'lük döndürme tabloları verir; açı radyandır. `translate` kaydırma, `compose` birden çok hareketi tek matrise birleştirir (`compose(A, B)`: önce B, sonra A). `transform_points` bu matrisleri nokta listesine uygular.

**Kamera:** `look_at(eye, target)` dünyayı kameranın gözünden yeniden yazar. Sonuçta kamera (0,0,0)'da durur, baktığı yer +z yönünde olur. Kamera dümdüz yukarı ya da aşağı bakıyorsa "yukarı" yönü işe yaramaz; fonksiyon o zaman kendisi başka bir eksen seçer, çökmez.

**Projeksiyon:** `project_perspective` uzaktakini küçük gösterir: ekrandaki x, `x * focal / z` kadar merkezden uzaklaşır. Mesafe iki katına çıkınca boyut yarıya iner. `project_orthographic` mesafeye bakmaz (2.5D ve izometrik sahneler için). İkisi de tamsayı piksel koordinatı ve "görünür mü" listesi döndürür.

**Kamera arkası:** z'si `near` (0,1) değerinden küçük olan nokta görünmez sayılır ve bölme hiç yapılmaz. Böylece kameranın arkasındaki ya da tam üstündeki nokta sıfıra bölme hatası vermez, sadece listeden düşer.

**Yuvarlama:** `floor(x + 0.5)` kullanılıyor, numpy'ın `round`'u değil. `round` 2,5'i 2'ye, 3,5'i 4'e yuvarlar (çift sayıya yuvarlama); tam yarımda kalan noktalar bazen sola bazen sağa kayar. `floor(x + 0.5)` her zaman aynı yöne yuvarlar.

**`tests/test_render3d.py`** aşama 1 için 10 test içerir: uzaklık iki katına çıkınca boyutun yarıya inmesi, (1,0,0)'ın y ekseninde 90° dönünce (0,0,-1)'e gitmesi, ortografik projeksiyonda boyutun değişmemesi, kamera arkasındaki noktanın hata vermeden elenmesi. Ayrıca `look_at`, `compose` sırası ve döndürmenin uzunluğu bozmadığı test edilir.

---

## Aşama 2: Mesh (`mesh.py`)

**`engine/render3d/mesh.py`** 3D objeyi tutar: `vertices` köşelerin konumu, `faces` üçgenler (her biri üç köşe numarası), `edges` tel kafeste çizilecek kenarlar. `Mesh.from_polygons` dörtgen yüzleri üçgenlere böler ama kenarları orijinal dörtgenin çevresinden alır. Böylece küp 12 üçgenden oluşur ama sadece 12 kenarı vardır, yüzün ortasında köşegen çizgi görünmez.

**Hazır şekiller:** `make_cube(size)` (8 köşe, 12 üçgen, 12 kenar), `make_pyramid(size)` (5 köşe, 6 üçgen, 8 kenar) ve `make_plane(w, d)` (yere yatan, yukarı bakan dikdörtgen). Hepsinin merkezi orijinde. Üçgenlerin köşe sırası özenle seçildi: `cross(b-a, c-a)` her zaman objenin dışına bakar. Aşama 3'te arkada kalan yüzleri elemek bu kurala dayanacak.

**`load_obj(path)`** Blender'dan çıkan basit .obj dosyasını okur. Sadece `v` (köşe) ve `f` (yüz) satırlarına bakar, `vt`, `vn`, `o`, `s` gibi satırları atlar. `f 1/2/3` yazımında ilk sayıyı alır, negatif numarayı sondan sayar. Blender'da z ekseni izleyiciye doğru, bizde ileri doğru bakar; bu yüzden z'nin işareti çevrilir ve yüzlerin köşe sırası ters çevrilir, yüzler yine dışa bakar (`flip_z=False` ile kapatılabilir).

**`draw_wireframe(img, p, mesh, model, camera, role)`** kenarları 1 piksel kalınlığında çizer. Çizim PIL'in `ImageDraw.line`'ı ile yapılır: bu fonksiyon anti-aliasing yapmaz, yani ara ton üretmez. Renk sadece palet rolünden gelir (`p[role]`). Kameranın arkasına uzanan kenar, aşama 1'deki gibi atılmaz: `near` düzleminde kesilir, görünen parçası çizilir.

**`Camera` (math3d.py'ye eklendi)** kameranın bütün ayarlarını tek nesnede tutar: `eye`, `target`, `focal`, `center`, perspektif ya da ortografik. `camera.view()` look_at matrisini, `camera.project()` piksel koordinatını verir.

**`tools/render3d_checks.py`** kontrol görsellerini `output/render3d_checks/` klasörüne çizer (video render etmez): `01_wireframe_cube.png`, gece göğü üstünde döndürülmüş tel kafes küptür. **`tests/data/quad_cube.obj`** test için küçük bir küp dosyası; içindeki dörtgen yüzler, farklı `f` yazımları ve atlanacak satırlar okuyucuyu sınar. Bu aşama 7 test ekledi; toplam 17 test var.

---

## Aşama 3: Rasterizer (`raster.py`)

**`engine/render3d/raster.py`** üçgenleri dolu olarak boyar. Yöntem barycentric (kenar fonksiyonu): üçgenin ekrandaki kutusunda her pikselin ortasına "üç kenarın da iç tarafında mısın?" diye sorulur, cevap evetse piksel boyanır. Bunu scanline'a tercih ettik çünkü tek bir kural var: satırları sıralamak, üçgeni ikiye bölmek ya da kenar adımlamak gerekmiyor. Ayrıca numpy kutudaki bütün pikselleri tek seferde hesaplayabiliyor. Aynı hesap üç ağırlık da verir (piksel hangi köşeye ne kadar yakın; toplamları 1) ve derinlik bu ağırlıklarla bulunur.

**`RenderTarget`** üç tampon tutar. `color` pikselin palet rengidir. `depth` kameraya uzaklıktır; `inf` "boş" demektir. `object_id` pikseli hangi objenin boyadığını tutar (-1 boş); ileride kontur çizerken kullanılacak. `composite(img)` sadece boyanmış pikselleri arka planın üstüne koyar. `digest()` üç tamponun özetini verir; aynı girdi her zaman aynı özeti verir.

**z-buffer:** Her piksel o ana kadarki en yakın derinliği hatırlar. Yeni bir üçgen o pikselde daha yakın değilse yazamaz. Bu yüzden üçgenlerin hangi sırayla çizildiği sonucu değiştirmez. Perspektifte derinlik `1/z` üzerinden karıştırılır, çünkü ekranda düz bir çizgi boyunca `z` değil `1/z` düzgün değişir. Ortografikte `z`'nin kendisi karıştırılır.

**Arka yüz eleme (`front_facing`):** Aşama 2'deki kural sayesinde `cross(b-a, c-a)` her yüzün dışa bakan okudur. Ok kameraya doğru bakmıyorsa yüz arkası dönük demektir ve çizilmez. Bu, kapalı bir objede üçgenlerin yaklaşık yarısını hiç hesaplamadan atar.

**Üst-sol kuralı:** İki üçgenin ortak kenarına tam denk gelen piksel ikisinin de içinde sayılsaydı iki kez boyanırdı; hiçbirinde sayılmasaydı arada delik kalırdı. Kural, bu pikseli sadece üst ya da sol kenarına denk geldiği üçgene verir. Test: 10x10'luk kare iki üçgenden çizilince tam 100 piksel çıkıyor, ortak piksel yok.

**Bilinen sınırlama (near):** Köşelerinden biri bile `near`'dan yakında ya da kameranın arkasında olan üçgen tamamen atlanır. Gerçek kırpma (üçgeni near düzleminde kesip görünen parçasını çizmek) henüz yok. Sonuç: kamera bir objeye çok yaklaşırsa ya da içinden geçerse, objenin yakındaki üçgenleri bir anda kaybolur. Zemin gibi kameranın altından arkasına uzanan büyük yüzeyler bu yüzden küçük parçalara bölünmeli.

**`Mesh.roles_per_polygon`** (mesh.py) her orijinal yüze bir palet rolü verir. Küpün 6 yüzü için 6 rol verilir, fonksiyon bunu 12 üçgene dağıtır. Kontrol görseli `02_solid_cube.png`, 01'deki küpün aynısıdır, yüzleri farklı düz renklerle boyanmış. Bu aşama 6 test ekledi; toplam 23 test var. Bu küp yaklaşık 2 ms'de çiziliyor.

---

## Aşama 4: Gölgelendirme (`shading.py`)

**`engine/render3d/shading.py`** her yüze ışığa ne kadar baktığına göre renk verir (flat shading: bir yüz, tek ışık değeri). Yüzün dışa bakan oku ile ışığa giden yön karşılaştırılır (`dot`). Ok tam ışığa bakıyorsa 1, tam ters bakıyorsa -1 çıkar. `light_values` bunu 0-1 arasına çevirir. `wrap=1` (yarım Lambert) seçiliyken ışığa sırtı dönük yüzler de kademeli koyulaşır. `wrap=0` (klasik Lambert) seçilirse ışığı görmeyen bütün yüzler aynı koyulukta kalır.

**Rampa:** 0-1 arasındaki ışık değeri, koyudan parlağa sıralı palet rollerinden oluşan bir listeye (rampaya) çevrilir. `ramp_pick` değerin rampada hangi iki komşu rengin arasına düştüğünü ve aradaki payı (`t`) bulur. Örneğin 5 basamaklı rampada 0,6 değeri 2,4'e düşer, yani 3. ve 4. rengin arasıdır ve pay 0,4'tür. Uçlar saftır: 0 en koyu renk, 1 en parlak renk olur, dither karışmaz.

**Dither:** İki renk arasındaki pay Bayer 4x4 deseniyle dağıtılır. Piksel üstteki renge boyanır eğer `t > BAYER4[y % 4, x % 4]`; bu, `dither_gradient` ile aynı kuraldır. `BAYER4` motordan (`engine.pixelkit`) import edilir, kopyalanmaz. Desen ekrana sabittir, objeye değil: obje dönerken desen yerinde durur, yüzeyde kaymaz. Her piksel rampadaki rollerden biri olduğu için palet dışı renk üretilemez.

**Onaylı rampalar (2026-12-07):**
| Rampa | Basamaklar | Kullanım |
|---|---|---|
| `blood` | bg0 → main_dk → main → main2 | bordo obje: pelerin, tabut |
| `stone` | bg0 → bg2 → mid → brown → light | şato, taş, ahşap |
| `chrome` (geçici) | bg0 → night → moon → light → glow | Y2K küp, krom |

`blood` önce glow'la bitiyordu; main2'den glow'a geçiş dither'la pembe bir gürültü yaptığı için glow çıkarıldı. `chrome` henüz kesin değil: light ve glow sıcak renkler, palette soğuk bir beyaz yok. Karar ayrıca verilecek. `stone` aslında kahve ve ahşap tonunda, çünkü palette gri yok.

**raster.py değişikliği:** `draw_triangle` artık iki renk ve bir pay alabiliyor (`color2`, `t`). Bu durumda üçgen iki renk arasında dither'la dolar. Çizim öncesi ortak hazırlık (kamera uzayı, arka yüz ve near kuralı) `prepare_mesh` adında ayrı bir fonksiyona taşındı. Böylece `draw_mesh` (düz renk) ve `draw_shaded_mesh` (ışıklı) aynı kuralları kullanıyor.

**Bilinen durumlar (sonra denenecek):** Işık iki basamağın arasına düşünce düz yüzün tamamı düzgün bir dither desenine dönüşüyor ve 4x büyütmede örgü dokusu gibi görünüyor. Dither'sız "en yakın basamak" seçeneği denenecek. `wrap=1` yüzünden görünen yüzler rampanın üst yarısında kalıyor; `blood` küpünde üst ve ön yüz bu yüzden birbirine yakın. Kontrol görselleri: `03_ramps.png` (her rampanın renkleri, 0→1 şeridi ve ışıklı küp) ve `03_blood_before_after.png` (onay için tek seferlik üretildi, repo'da üreten kodu yok). Bu aşama 4 test ekledi; toplam 27 test var.

### Aşama 4 eki: düz yüz (`face_dither`, 2026-12-07)

**`draw_shaded_mesh(..., face_dither=False)`** artık varsayılan olarak her yüzü tek düz renkle boyar. `ramp_nearest` ışık değerini rampanın en yakın basamağına yuvarlar; örneğin 5 basamakta 0,6 değeri 2,4'e düşer ve 2. basamak seçilir. Eski davranış `face_dither=True` ile hâlâ kullanılabilir. Seçenek sadece düz (flat) yüzleri etkiler; `dither_gradient`, `dither_circle` ve ileride yazılacak yumuşak gölgelendirme bundan etkilenmez.

**Neden:** İki basamağın arasına düşen bir yüzün tamamı düzgün bir dither desenine dönüşüyordu ve 4x büyütmede örgü dokusu gibi görünüyordu. Düz modda küpün üç yüzü üç net tona ayrılıyor (`07_face_dither_compare.png`).

**Bedeli:** Obje dönerken yüzün ışık değeri bir basamak sınırını geçtiği anda renk tek karede atlıyor. Küp y ekseninde dönerken bu her 90°'de bir oluyor (74,25°, 164,25°, ...): sağ yüz kameraya dönerken main_dk'den main'e geçiyor. `08_face_dither_rotation.png` bu açıları zaman çizgisinde amber çentikle gösterir. Uyarı: küp 90°'de kendisiyle aynı göründüğü için 45° aralıklı 8 kare sadece 2 farklı görüntü verir; atlama açıları ayrıca 0,25° adımla hesaplanır. Yavaş dönüşte bu atlama görünebilir; videoda denenince karar verilecek.

---

## Aşama 5: Kontur ve kamera (`outline.py`, `camera.py`)

**`engine/render3d/outline.py`** render bittikten sonra tamponlara bakıp obje kenarlarına 1 piksellik `bg0` çizgi basar. Yan yana iki piksel farklı objeye aitse (`object_id`) ya da derinlikleri birden sıçrıyorsa (fark, yakın olanın derinliğinin %10'undan büyükse), arada bir kenar vardır. Çizgi kenarın kameraya yakın tarafındaki piksele basılır. Böylece çizgi öndeki objeye ait olur, arkadakinin şeklini yemez ve hep 1 piksel kalır. Boşlukla komşu pikselin derinliği sonsuz sayılır, bu yüzden siluet her zaman objenin kendi kenar pikselidir. `apply_outline(rt, p, enabled=False)` hiçbir şey yapmaz.

**Değen objeler:** Bir küp zemine oturduğunda temas çizgisinde iki tarafın derinliği neredeyse eşittir. "Yakın olan" kuralı orada pikselden piksele taraf değiştiriyor ve çizgi kesik kesik çıkıyordu. Bu yüzden derinlik sıçraması yoksa çizgi büyük `object_id`'li objeye gider. Kural: zemine en küçük id'yi ver, çizgi üstündeki objenin kenarında kalsın. Aynı objenin yüzleri arasındaki kenarlar (küpün köşeleri) çizgi almaz; onları gölgelendirme ayırır.

**`engine/render3d/camera.py`**: `Camera` sınıfı `math3d.py`'den buraya taşındı. Ayarları `eye`, `target`, `mode` (`"perspective"` ya da `"orthographic"`), `focal` / `scale` ve `center`. `Camera.isometric()` pixel art izometrisi kurar: ortografik, 45° yandan ve 30° yukarıdan bakar. 30°'de yerdeki kenarlar ekranda 2 piksel yana 1 piksel aşağı gider (2:1), merdiven düzenli çıkar. Matematiksel izometri 35,26°'dir; orada eğim düzensiz olur. `move(delta)` kamerayı bakış yönünü değiştirmeden kaydırır.

**Pixel snapping (`snap=True`):** Kamera yarım piksel kayınca her köşe kendi başına yuvarlanır: kimi bir sonraki piksele atlar, kimi atlamaz, kenarların merdiveni karede kaynar. Çözüm şu: dünyada sabit bir çapa noktası (`snap_anchor`, varsayılan dünya merkezi) seçilir. Bu noktanın ekrandaki konumunun kesirli kısmı bütün noktalardan çıkarılır; böylece çapa her karede tam piksele oturur ve sahne onunla birlikte tam piksel adımlarla kayar. Ortografikte bu kesindir: her kare bir öncekinin birebir kaydırılmış halidir. Perspektifte sadece çapa derinliğindeki noktalar kesin oturur; yakın ve uzak noktalar farklı hızda kaydığı için (paralaks) onlarda biraz titreme kalabilir. Bu bilinen bir sınırlamadır. Örnek (testten): ortografik kamera her karede 0,3 piksel kaydırılınca sahne sırasıyla 0, 0, 1, 1, 1, 2, 2, 2, 2, 3 piksel kayar. Bu dizi `floor(0,3·k + 0,5)` yuvarlamasının birebir sonucudur. (Aşama 5 özetinde ilk önce 0, 0, 0, 1, 1, 1, 1, 2, 2, 3 yazılmıştı; o dizi testten alınmamıştı ve yanlıştı. Çapa ilk karede zaten tam piksele oturduğu için ek bir kesirli kayma da yoktur.)

**Diğer değişiklikler:** `project_perspective` ve `project_orthographic` artık `round_px=False` ile yuvarlanmamış (float) konum da verebiliyor; snapping bunu kullanıyor. Kontrol görselleri: `04_outline_cube.png` (kontur kapalı ve açık; küp ve arkasında piramit) ve `05_iso_scene.png` (izometrik kamera, zemin ve 3 küp, kontur ve snapping açık). Not: `bg1` arka planda `bg0` kontur çok belirgin değil, çünkü iki renk birbirine yakın. Bu aşama 6 test ekledi; toplam 36 test var.


---

## Aşama 6: Sahne (`scene3d.py`) ve bitiş

**`engine/render3d/scene3d.py`** objeleri, ışığı ve kamerayı bir arada tutar. Her objenin bir adı, varsayılan dönüşümü, rampası, kontur anahtarı ve `is_ground` bayrağı vardır. `render(img, box, p, camera=None, transforms=None)` sahneyi mevcut Pillow tuvalinin `box` bölgesine çizer. Arka plan şeffaftır: sadece 3D'nin boyadığı pikseller yazılır, geri kalanına dokunulmaz (test her pikseli tek tek karşılaştırır). Scene3D kendi zamanını tutmaz; açı ve kamera konumu her karede dışarıdan, video kodunun cues + easing sisteminden gelir.

**object_id artık sahnenin işi:** Kullanıcı id vermez. `is_ground=True` objeler en küçük id'leri alır, diğerleri ekleme sırasıyla gelir. Zemin sona eklense bile temas çizgisi küpün kenarında kalır; test bunu ve bayrak olmadan çizginin zemine kaydığını kontrol eder.

**Kontur rengi:** `apply_outline(..., outline_color="bg0")` ve `Scene3D(outline_color=...)`. Varsayılan `bg0`, davranış değişmedi. Obje başına `outline=False` o objenin pikseline çizgi basılmasını engeller. Karşılaştırma görseli `09_outline_color.png`: aynı sahne `bg1` ve `night` arka planlarda, `bg0` / `main_dk` / `mid` konturla. Seçim Burak'ın.

**`make_sphere(radius, rings, segments)`** (mesh.py): UV küre. 16x16'lık küre 242 köşe ve 480 üçgendir; süre ölçümü için kullanıldı. Ölçüm (270x480, bu laptop): tek küp ~3 ms/kare, küre ~18 ms/kare.

Kontrol görseli `06_composite.png`: dither'lı gece göğü (2D), arkada ışıklı küp (3D, güvenli kutudan büyük bölgeye çizildi), önde küpe binen maskot (2D) ve güvenli kutuda tek satır yazı. Bu aşama 6 test ekledi; toplam 42 test var.
