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

**Yuvarlama:** `floor(x + 0.5)` kullanılıyor, numpy'ın `round`'u değil. `round` 2,5'i 2'ye, 3,5'i 4'e yuvarlar (çifte yuvarlama); kenarlar karede titrer. `floor(x + 0.5)` her zaman aynı yöne yuvarlar.

**`tests/test_render3d.py`** aşama 1 için 10 test içerir: uzaklık iki katına çıkınca boyutun yarıya inmesi, (1,0,0)'ın y ekseninde 90° dönünce (0,0,-1)'e gitmesi, ortografik projeksiyonda boyutun değişmemesi, kamera arkasındaki noktanın hata vermeden elenmesi. Ayrıca `look_at`, `compose` sırası ve döndürmenin uzunluğu bozmadığı test edilir.
