# render3d: doğrudan pixel 3D

`engine/render3d/`, 3D sahneleri pixel-studio'nun 2D motoruyla aynı kurallarla çizer: 270x480 tuval, sadece palet renkleri, anti-aliasing yok. Sahne yüksek çözünürlükte çizilip sonradan pikselleştirilmez; en baştan küçük tuvale, piksel piksel çizilir. Böylece 3D kareler 2D videolarla aynı görünür ve aynı x4 büyütme, dither ve CRT bitişinden geçer.

Mevcut 2D kod, objeler, ses ve videolar bu modülden etkilenmez. Yeni bağımlılık yok: sadece numpy ve Pillow. Testler `tests/test_render3d.py` içinde (`python tests/test_render3d.py` ya da pytest).

**Koordinat kuralı (bütün aşamalar):** x sağa, y yukarı, z ileri (kameranın baktığı yön). Kameranın önündeki noktanın z'si pozitiftir. Ekranda (0,0) sol üst köşedir ve y aşağı doğru artar.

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

**`RenderTarget`** üç tampon tutar. `color` pikselin palet rengidir. `depth` kameraya uzaklıktır; `inf` "boş" demektir. `object_id` pikseli hangi objenin boyadığını tutar (-1 boş); aşama 5'te kontur çizerken kullanılacak. `composite(img)` sadece boyanmış pikselleri arka planın üstüne koyar. `digest()` üç tamponun özetini verir; aynı girdi her zaman aynı özeti verir.

**z-buffer:** Her piksel o ana kadarki en yakın derinliği hatırlar. Yeni bir üçgen o pikselde daha yakın değilse yazamaz. Bu yüzden üçgenlerin hangi sırayla çizildiği sonucu değiştirmez. Perspektifte derinlik `1/z` üzerinden karıştırılır, çünkü ekranda düz bir çizgi boyunca `z` değil `1/z` düzgün değişir. Ortografikte `z`'nin kendisi karıştırılır.

**Arka yüz eleme (`front_facing`):** Aşama 2'deki kural sayesinde `cross(b-a, c-a)` her yüzün dışa bakan okudur. Ok kameraya doğru bakmıyorsa yüz arkası dönük demektir ve çizilmez. Bu, kapalı bir objede üçgenlerin yaklaşık yarısını hiç hesaplamadan atar.

**Üst-sol kuralı:** İki üçgenin ortak kenarına tam denk gelen piksel ikisinin de içinde sayılsaydı iki kez boyanırdı; hiçbirinde sayılmasaydı arada delik kalırdı. Kural, bu pikseli sadece üst ya da sol kenarına denk geldiği üçgene verir. Test: 10x10'luk kare iki üçgenden çizilince tam 100 piksel çıkıyor, ortak piksel yok.

**Bilinen sınırlama (near):** Köşelerinden biri bile `near`'dan yakında ya da kameranın arkasında olan üçgen tamamen atlanır. Gerçek kırpma (üçgeni near düzleminde kesip görünen parçasını çizmek) henüz yok. Sonuç: kamera bir objeye çok yaklaşırsa ya da içinden geçerse, objenin yakındaki üçgenleri bir anda kaybolur. Zemin gibi kameranın altından arkasına uzanan büyük yüzeyler bu yüzden küçük parçalara bölünmeli.

**`Mesh.roles_per_polygon`** (mesh.py) her orijinal yüze bir palet rolü verir. Küpün 6 yüzü için 6 rol verilir, fonksiyon bunu 12 üçgene dağıtır. Kontrol görseli `02_solid_cube.png`, 01'deki küpün aynısıdır, yüzleri farklı düz renklerle boyanmış. Bu aşama 6 test ekledi; toplam 23 test var. Bu küp yaklaşık 2 ms'de çiziliyor.
