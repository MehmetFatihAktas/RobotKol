# RobotKOL — Mekanik Final (Vector-Link Model)

> Bu dosya **gerçek robottan ölçülmüş** geometriyi tutar (2026-06-04).
> Önceki `12_mekanik_olcu_formu.md` artık geçersiz — tüm sayılar burada
> ve `pc_host/autonomy/config/phone_ip_teensy.example.json` `arm_geometry`
> bloğunda. `kinematics.py` default `ArmGeometry()` de aynı değerleri içerir.

## 1. Genel

- Mekanik = 4 NEMA17 stepper (J1..J4) + 2 servo (S1, S2)
- Her stepper bir aktüatör (redüktör 28.4:1) ile bağlı
- **Sıfır poz:** kol tamamen dik (yukarı, +Z yönüne), tüm joint açıları 0°
- **World frame:** +X kullanıcının sağı, +Y kullanıcıya doğru (öne), +Z yukarı
- Kullanıcı +Y tarafından bakıyor
- Telefon ön kamerası tepsi üstünde yatık → kamera +Z yönüne bakıyor

## 2. Joint mutlak konumları (sıfır pozda, world frame, mm)

| Joint | x | y | z | mil ekseni (sıfır pozda) | not |
|---|---|---|---|---|---|
| **J1** (taban yaw) | 80 | 80 | 100 | **+Z** | TABAN 60 mm + AKTÜATÖR 40 mm = 100 mm |
| **J2** (omuz pitch) | 40 | 80 | 160 | **−X** | J1'den 40 mm sola (aktüatör kalınlığı) |
| **J3** (dirsek pitch) | 80 | 80 | 340 | **+X** | J2'nin tersi yön → x telafi edilir |
| **J4** (forearm pitch) | 40 | 80 | 520 | **−X** | J3'ün tersi yön |
| **S1** (bilek yaw) | 70 | 60 | 660 | **+Z** | J4'ten kola +30 mm sağa, −20 mm geriye |
| **S2** (bilek roll) | 85 | 60 | 720 | **+Y** | S1'den +15 mm sağa |
| Tepsi merkezi | 70 | 140 | 780 | — | S2 tutacağı 60 mm + tepsi orta noktası |
| **Kamera lens** | 150 | 140 | 780 | bakış +Z | Tepsi merkezinden +80 mm sağa (ön kamera) |

## 3. Göreli link vektörleri (sıfır pozda, mm)

Bu, FK'da kullanılan asıl veridir.

| Link | dx | dy | dz | L (mm) |
|---|---|---|---|---|
| Base → J1 axis | 80 | 80 | 100 | — (world base pos) |
| J1 → J2 | −40 | 0 | 60 | 72.1 |
| J2 → J3 | +40 | 0 | 180 | 184.4 |
| J3 → J4 | −40 | 0 | 180 | 184.4 |
| J4 → S1 | +30 | −20 | 140 | 144.5 |
| S1 → S2 | +15 | 0 | 60 | 61.8 |
| S2 → Tepsi merkez | −15 | +80 | 60 | 100.6 |
| Tepsi → Kamera | +80 | 0 | 0 | 80.0 |

**Doğrulama:** sıfır pozda tüm vektörlerin world sum:
- x: 80 + (−40+40−40+30+15−15+80) = 80 + 70 = **150** ✓
- y: 80 + (0+0+0−20+0+80+0) = 80 + 60 = **140** ✓
- z: 100 + (60+180+180+140+60+60+0) = 100 + 680 = **780** ✓

## 4. Mekanik detaylar (referans / sim için)

### Taban yapısı
- Siyah silindirik TABAN: çap 120 mm, yükseklik 60 mm
- TABAN üstünde J1 AKTÜATÖR: çap 80 mm, yükseklik 40 mm
- J1 çıkış mili z = 100 mm (TABAN + AKTÜATÖR)

### J2 / J3 / J4 yapısı (her biri)
- NEMA17 stepper motor (yatay) + AKTÜATÖR (redüktör 28.4:1) seri bağlı
- Her aktüatör 80 mm çap, 40 mm kalınlık
- "Mil ucu" yönü kullanılan tarafa bağlı: J2 −X, J3 +X, J4 −X (alternating)
- Bu nedenle eklem konumları X yönünde ±40 mm zigzag yapıyor

### Link 1 (J2→J3) ve Link 2 (J3→J4) çubukları
- Görünür çubuk uzunluğu **180 mm**
- Çubuk uçlarında **8 cm çap × 3 cm kalınlık** flanş diskleri (aktüatör flanşına bağlanıyor)
- 3D düz mesafe 184.4 mm (X telafisi var)

### S1 + S2 wrist
- J4 ucundaki kola küçük servo S1 bağlı (yaw, +Z ekseni)
- S1 üstünde S2 (roll, +Y ekseni)
- S2'nin ucunda **6 cm tutacak**, tepsiyi çeviriyor

### Tepsi
- 19 cm × 10 cm × 2 cm (X × Y × Z), yatay
- Kullanıcının verdiği "tepsi orta üst nokta" = **ön kenar ortası**, koordinat (70, 90, 780)
- Tepsi gerçek merkezi (= telefon yatak merkezi) = (70, 140, 780)

### Kamera lens
- Telefonun **ön kamerası** kullanılıyor
- Tepsi merkezinden +X yönünde **80 mm** offset (telefon kamerası uç köşeye yakın)
- Bakış yönü +Z (telefon ekran yukarıda, ön kamera tavana bakar)

## 5. Joint axes (kinematics.py default ile aynı)

```
J1: axis +Z (local)        — yaw (taban dönüşü)
J2: axis -X (local)        — pitch
J3: axis +X (local)        — pitch (J2'nin tersi yön)
J4: axis -X (local)        — pitch (J3'ün tersi yön, J2 ile aynı)
S1: axis +Z (local)        — yaw (bilek dönüşü)
S2: axis +Y (local)        — roll (tepsi yan yatış)
```

**Önemli:** Bu eksenler her joint'in **lokal frame**'inde tanımlı. Sıfır
pozda lokal frame world ile çakışıyor; joint açıları geldikçe her bir
sonraki eksen önceki rotasyonlar altında dönüyor.

## 6. Pozitif yön kabulü (sözel, jog testi sonrası fix'lenecek)

| Joint | + komut → fiziksel hareket |
|---|---|
| J1 + | +Y tarafından bakarken **CCW** (yukarıdan saat-tersi) |
| J2 + | kol **+Y tarafına** eğilir (z düşer, y artar) |
| J3 + | uç **-X tarafına** eğilir |
| J4 + | uç **+X tarafına** eğilir |
| S1 + | tepsi yatay düzlemde **CCW** (yukarıdan saat-tersi) |
| S2 + | tepsi sağ kenarı aşağı / sol kenarı yukarı (roll) |

> Bu kabul edilen yön konvansiyonu **kinematics.py FK** ile uyumlu olarak
> seçildi. Bench'te jog testinde motor başka yöne giderse Teensy
> firmware'de step yönü ters çevirilebilir veya config'de `j*_sign`
> değişikliğiyle düzeltilebilir.

## 7. Geçici yazılım limit'leri (ilk bench)

```
J1: ±45°
J2: ±20°
J3: ±20°
J4: ±20°
S1: 0-180°  (servo native)
S2: 0-180°
```

`config/phone_ip_teensy.example.json` → `teensy.joint_limits_deg` aynı.

**Mekanik hard-stop limit'leri henüz ölçülmedi.** Üretici verisi 28.4:1
gearbox tipik ±180° verir ama kabloluk + kasa engelleri olabilir. Jog
testinden sonra ölçülecek.

## 8. Eksik veriler

- Tablet/telefon ağırlığı ve payload momentum hesabı
- Tepsinin tek başına ağırlığı
- AS5600 encoder zero referansları (her joint için `raw_zero`)
- Mekanik hard-stop fiziksel limit'leri
- Park / güvenli home pozisyonu

Bunlar kinematik için **kritik değil**, kontrol/güvenlik tarafında lazım
olunca eklenecek.

## 9. Sim güncellemesi

`sim/src/main.js` içindeki `geometry` bloğu hala **eski** değerleri (Y
offset'li) kullanıyor. Sim'in 3D modeli yeni geometriye **henüz uyumlu
değil** — yön testleri sim ile yapılırsa sapma olur. Sim güncellemesi
ayrı bir iş paketi.

Şimdilik **doğru olan tek kaynak:** bu dosya + config `arm_geometry`
bloğu + `kinematics.py` default `ArmGeometry()`.

## 10. Bu dosyayı kim kullanır

| Bileşen | Dosya | Bu dosyaya nasıl bağlı |
|---|---|---|
| Forward Kinematics | `pc_host/autonomy/kinematics.py` | Default `ArmGeometry()` aynı sayıları içerir |
| Config | `pc_host/autonomy/config/phone_ip_teensy.example.json` | `arm_geometry` bloğu birebir |
| Self test | `pc_host/autonomy/self_test.py` | Zero pose kameranın (150, 140, 780) çıktığını doğrular |
| (TODO) Sim | `sim/src/main.js` | Henüz eski değerlerde |
| (TODO) Teensy firmware | `firmware/RobotKOL_Teensy/` | Sign convention firmware-side de tutarlı olmalı, jog testle doğrula |
