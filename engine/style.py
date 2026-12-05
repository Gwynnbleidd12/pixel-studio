"""style: görsel stil sürümü.

Her video kendi video.py'sinde hangi stili kullandığını bildirir:
    from engine import style
    style.use("v2")          # yeni videolar
    style.use("v1")          # eski videolar (001, 002); bildirmeyen video da v1 sayılır

v1: mevcut görünüm (keskin köşeli kutular, tek karede beliren öğeler). Eski videoların
    kareleri bu stille birebir aynı kalır.
v2: yumuşak hareket + göze rahat tasarım (yuvarlak paneller, hap etiketler, dither ile
    giriş/çıkış, odak karartma, yumuşak flaş). Bütün ayarlar STYLE_V2 sözlüğünde; bir değeri
    değiştirmek için sadece burayı düzenle.

ONAY (2026-12-06): köşe 3, hap etiket, giriş 6 kare, odak karartma %50 onaylandı.
v1 fonksiyonlarının (props.py) varsayılanları değişmez; v2 parçaları engine/ui_v2.py'de,
sadece açıkça çağrılınca çizilir. Düzen kuralları style v2'de safe_zone.check'e eklenir.
"""

STYLE_V1 = {"name": "v1"}

STYLE_V2 = {
    "name": "v2",
    # --- paneller (engine/ui_v2.rounded_panel)
    "panel_radius": 3,            # yazı kutusu köşesi: 2, 3 ya da 4 tuval pikseli
    "panel_fill": "night",        # panel içi rengi (palet rolü)
    "panel_border": "moon",       # 1 px kenarlık
    "shadow": True,               # dither'lı yumuşak gölge
    "shadow_offset": (1, 2),      # gölgenin sağa ve aşağı kayması
    "shadow_role": "bg0",         # gölge rengi
    "shadow_density": 0.5,        # gölge piksellerinin oranı (dither)
    # --- hap etiketler (rozet, bölüm etiketi, fps)
    "pill_chips": True,           # False: eski dikdörtgen çipler
    # --- giriş / çıkış
    "enter_frames": 6,            # giriş: 4 adımlı Bayer dither + yukarıdan iniş
    "exit_frames": 4,             # çıkış: tersi
    "enter_offset": 4,            # giriş başında kaç px yukarıda
    "stagger": 4,                 # aynı anda gelen öğeler arası gecikme (kare)
    "word_frames": 3,             # yazıda her kelimenin dither ile belirme süresi
    # --- sahne geçişi
    "crossfade_frames": 10,       # dither çapraz geçiş (8-12)
    # --- odak karartma
    "focus_dim": 0.5,             # odak dışındaki piksellerin kararan oranı (0-1)
    "focus_frames": 6,            # karartmanın giriş/çıkış süresi
    # --- flaş
    "flash_bright_frames": 2,     # en fazla 2 parlak kare
    "flash_fade_frames": 5,       # sönme (4-6), ease_out
    # --- düzen kuralları (safe_zone kontrolü, onaydan sonra)
    "max_items": 3,               # aynı anda en fazla 3 yazı/HUD öğesi
    "grid": 8,                    # bant içinde 8 px ızgara
    "max_accent": 1,              # ekranda en fazla 1 amber vurgu
}

STYLES = {"v1": STYLE_V1, "v2": STYLE_V2}
_current = "v1"


def use(name):
    """Videonun stilini seçer ('v1' ya da 'v2')."""
    global _current
    assert name in STYLES, name
    _current = name


def current():
    return _current


def get(key, default=None):
    """Geçerli stilin ayarı; v1'de v2 ayarları yoktur (default döner)."""
    return STYLES[_current].get(key, default)


def v2(key):
    """STYLE_V2 ayarı (stilden bağımsız; demo ve karşılaştırma için)."""
    return STYLE_V2[key]
