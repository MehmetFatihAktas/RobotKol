# RobotKOL — Proje Özeti + Encoder Sorunu Danışma Promptu

> Bu dosya iki bölümden oluşur:
> **A)** Projemiz hakkında toparlanmış tüm bilgi (referans için)
> **B)** Encoder I2C/AS5600 sorunu için başka bir AI'a veya foruma yapıştırılabilecek self-contained danışma promptu

---

# A) RobotKOL — Bildiklerimin Tamamı

## 1. Amaç
6-DOF masaüstü robot kol. Telefonun front-camera'sını **tepside** taşır, üzerinde yüzü gören canlıyı **gözüne bakarak takip** eder (face tracking via MediaPipe BlazeFace + IBVS). Sunum: **2026-06-09 (yarın)**.

## 2. Donanım

### Mikrodenetleyici / hesaplama
| Birim | Rol | Not |
|---|---|---|
| **Teensy 4.0** | Gerçek zamanlı motor + servo + encoder + telemetri | USB-Serial 115200 ile Pi/PC'ye bağlı |
| **Windows 11 PC** | Yüksek seviye: kinematics, face tracking, Xbox bridge | Pi 5 kullanıldı, iptal edildi (CSI kamera ile crash) |
| ~~Raspberry Pi 5~~ | İptal | Ubuntu 24.04 + libcamera çalışıyordu ama IMX708 cable problemleri sürekliydi |

### Aktüatörler
| #  | Tip | Sürücü | Yer |
|---|---|---|---|
| J1 | NEMA17 + 28.4:1 planetary gearbox | TMC2209 (S2209 V4.0 breakout) | Taban yaw (+Z) |
| J2 | NEMA17 + 28.4:1 | TMC2209 | Omuz pitch (-X) |
| J3 | NEMA17 + 28.4:1 | TMC2209 | Dirsek pitch (+X) |
| J4 | NEMA17 + 28.4:1 | TMC2209 | Bilek pitch (-X) |
| S1 | MG996R hobi servo | PWM (Teensy pin 15) | Bilek yaw (+Z) |
| S2 | MG996R hobi servo | PWM (Teensy pin 14) | Tepsi roll (+Y) — **HASAR ŞÜPHELİ, disable** |

### Sensörler
- **4× AS5600** manyetik encoder (her motor şaftında, gearbox-PRE)
- **PCA9548A** I2C mux (kanallar 1, 2, 4, 6 → 4 encoder)
- Mıknatıs → çelik mil yapışık (AGC kontrolü yapılmadı, planlanıyordu)

### Güç
- 4-rail PSU: motor (12V büyük), servo (5V/3A), Teensy (5V USB), encoder/I2C (3.3V Teensy regülatör)
- TMC2209 RMS akım = 1500 mA (kodda set ediliyor, 1.5A maks)
- Battery sensor var (telemetride battery_v alanı)
- **Sorun**: batarya <10V altında buck çıkışı bozuluyordu, kullanıcı şarjda tutuyor

## 3. Mekanik (vector-link, 13_mekanik_olcu_FINAL.md, 2026-06-04)

Zero pozda kamera lens dünya koordinatında **(150, 140, 780) mm**, +Z'ye bakar.

```
base (80,80,100)
  └─ J1 yaw +Z      link (-40,  0,  60) →
       └─ J2 pitch -X  link ( 40,  0, 180) →
            └─ J3 pitch +X  link (-40,  0, 180) →
                 └─ J4 pitch -X  link ( 30, -20, 140) →
                      └─ S1 yaw +Z   link ( 15,   0,  60) →
                           └─ S2 roll +Y  link (-15,  80,  60) →
                                └─ tray center → +X 80mm → kamera lens
```

Joint zigzag pattern (J2 -X, J3 +X, J4 -X) önemli — sign conventions kinematics.py + sim/src/main.js + bridge'de senkron.

## 4. Yazılım Stack

### Teensy firmware (`firmware/RobotKOL_Teensy/RobotKOL_Teensy.ino`)
- AccelStepper × 4 (STEP/DIR, microstep 16)
- TMC2209 UART (Serial2) — adresleme MS1/MS2, akım koddan
- AS5600 via PCA9548A (Wire1)
- ArduinoJson telemetri 20Hz
- Komutlar: `en`, `move`, `mv_speed`, `stop`, `home`, `park`, `servo_direct`, `servo_sweep`, `tmc_status`, `diag`, `enc_disable`, `scan_i2c`
- Defensif boot: TMC version=0/0xFF ise skip (motor gücü yoksa)
- `encoder_disabled` flag: I2C tikalı oluşursa loop'u yememesi için bypass

### Pi/Windows tarafı (`pc_host/`)
| Dosya | Rol |
|---|---|
| `autonomy/kinematics.py` | Vector-link FK (numpy quaternion), `forward_kinematics()`, `WorkspaceLimits`, `pose_safety_report` |
| `autonomy/encoder.py` | `EncoderCalibration` dataclass, `watchdog_check`, `joint_phase_error_deg`, `joint_deg_from_motor_enc` |
| `autonomy/self_test.py` | Birim test (geometri, sign convention, limit kontrol) |
| `autonomy/face_tracking_demo.py` | MediaPipe + IBVS, telefon IP cam 192.168.1.64:8080 |
| `manual_xbox_bridge_win.py` | Xbox controller → JSON komut → Teensy. Stall detection, wrist leveling, limit clamp |
| `calibrate_joint_limits.py` | Demonstration-based limit calibration (wrap-aware, encoder okumadı) |
| `manual_cli.py` | Düz komut satırı testi |

### Sim (`sim/src/main.js`)
- Three.js, vector-link FK (kinematics.py ile senkron), slider'larla J1-S2
- Tray + kamera arrow gösterimi, ölçü etiketleri

### Konfigler
| Dosya | İçerik |
|---|---|
| `manual_profile_win.example.json` | Bridge ayarları, COM5, Conservative limit'ler |
| `pc_host/autonomy/config/phone_ip_teensy.example.json` | Face tracking + Teensy ayarları |
| `pc_host/autonomy/config/encoder_calibration.json` | raw_zero_deg, gearbox 28.4, threshold 3° |

## 5. Güvenlik Katmanları

| Katman | Ne yapar | Şu an aktif mi? |
|---|---|---|
| 1. Joint limit (soft) | Bridge `_candidate_safe`, target outside [lo,hi] reddedilir | Aktif — Conservative limit yazıldı |
| 2. Workspace bounds | Floor/base/camera bbox/max_reach (kinematics.WorkspaceLimits) | KAPALI — Bridge'den kaldırıldı (user istek) |
| 3. Mekanik hard-stop | Fiziksel parça çarpışmaları | Pasif, ölçülmedi |
| 4. Encoder watchdog | step counter vs encoder, fark > 3° → fault | KAPALI — Encoder okumuyor |
| 5. Adaptive stall detection | Komut gidiyor ama joint_deg değişmiyorsa → 2-8s cooldown | Aktif |
| 6. Wrist leveling | J4 otomatik telafi → tray yatay, J3 yükü azalır | Aktif |

## 6. Mevcut Durum (2026-06-08 akşam)

**Çalışıyor:**
- Sim: tarayıcıda interaktif, geometri doğru
- Bridge: Xbox ile manuel kontrol, limit clamp, stall detection
- Kinematics: vector-link FK doğrulandı (kamera lens 150,140,780 mm match)
- Conservative limit'ler her iki config'e yazıldı
- TMC2209 akım kontrolü çalışıyor (UART)
- Telemetri akıyor (joint_deg, target_deg, en, moving, parked, battery)

**Çalışmıyor / şüpheli:**
- **AS5600 encoder okuma** — telemetri `enc_deg` ya 0 ya stale (I2C lockup şüphesi)
- `diag` komutu `enc_ok=false` döner (ama telemetri'de bazen değer var)
- S2 servo hareketi düzensiz (hardware/potansiyometre şüphesi)
- Park homing manuel (kullanıcı eliyle hizalar) — endstop yok
- Bridge'in inandığı pozisyon ↔ gerçek pozisyon arasında doğrulama yok (encoder kapalı)

**Sunum stratejisi (yarın):**
- Birinci tercih: Sim demo + kod akışı anlatımı (sıfır risk)
- İkinci tercih: Canlı robot, küçük ±20° hareketler, Xbox kontrol
- Üçüncü tercih (riskli): Face tracking canlı

---

# B) Encoder Sorunu için Danışma Promptu

> Aşağıdaki promptu **başka bir AI'a (ChatGPT/Claude) veya bir forum'a (Arduino Forum, r/AskElectronics)** olduğu gibi yapıştırabilirsin. Self-contained, ek bağlam gerekmez.

---

```
KONTEKST
========
4-eksen NEMA17 robot kol projem var. Her motor şaftında AS5600 manyetik
encoder, PCA9548A I2C multiplexer üzerinden Teensy 4.0'a bağlı.
Mikrodenetleyici firmware'i AccelStepper + ArduinoJson kullanıyor,
PC tarafı Python + pyserial telemetri okur. Tüm fiziksel kablolama
multimetreyle doğrulandı.

DONANIM ÖZETİ
=============
- MCU: Teensy 4.0 (3.3V I2C native)
- Mux: PCA9548A breakout (0x70 adres, VCC=3.3V, 4.7k pull-up dahili)
- Encoder: 4× AS5600 (0x36 adres, VCC=3.3V, mıknatıs çelik mile yapışık)
- Bağlantı: Teensy SDA1/SCL1 (Wire1) → PCA9548A → kanallar 1, 2, 4, 6 →
  4 AS5600. Her kanaldan sadece bir AS5600 var.
- Power: 4-rail PSU. Encoder rayı 3.3V Teensy regülatörü.
- Stepper sürücü: TMC2209 (S2209 V4.0 breakout), UART Serial2, motor 12V
  ayrı rail, akım RMS 1.5A.

FIRMWARE KRITIK PARÇA
=====================
// PCA9548A kanal seçimi
void pcaSelect(uint8_t ch) {
  Wire1.beginTransmission(0x70);
  Wire1.write(1 << ch);
  Wire1.endTransmission();
}

// AS5600 raw oku
bool as5600Read(uint8_t ch, uint16_t &raw) {
  pcaSelect(ch);
  Wire1.beginTransmission(0x36);
  Wire1.write(0x0C);  // RAW_ANGLE high byte
  if (Wire1.endTransmission(false) != 0) return false;
  if (Wire1.requestFrom(0x36, (uint8_t)2) != 2) return false;
  uint16_t high = Wire1.read();
  uint16_t low  = Wire1.read();
  raw = ((high << 8) | low) & 0x0FFF;
  return true;
}

// Loop'ta encoder okuma (telemetri 20Hz)
if (!encoder_disabled) {
  for (int i = 0; i < 4; i++) {
    uint16_t raw;
    if (as5600Read(ENC_CHANNELS[i], raw)) {
      joint[i].encoder_raw = raw;
      joint[i].encoder_deg = raw * (360.0f / 4096.0f);
    }
  }
}

GÖZLEM / SORUN
==============
1. Telemetri JSON 20Hz akıyor (joint_deg, target_deg gibi alanlar düzgün
   değişiyor → seri haberleşme sağlıklı).
2. enc_deg alanı:
   - Bazen tüm 4 değer 0.0
   - Bazen son okunan değerde donmuş (stepper hareket etse de encoder
     değişmiyor — motor şaftı dönerken sayı sabit)
   - Bazen None / boş array
3. `diag` komutu enc_ok=[false,false,false,false] döner — yani
   as5600Read() istenen anda timeout/NAK üretiyor.
4. Bir Python script ile motorları disable edip kolu elimle çevirdiğimde
   bile encoder değerleri değişmiyor (Teensy reset sonrası).
5. Firmware'in `encoder_disabled` flag'i var — Pi tarafı bridge başlarken
   `enc_disable on=1` gönderiyor (I2C lockup loop'u yemesin diye). Bu
   bypass'ı kapatsam bile encoder düzgün okumuyor.
6. PCA9548A ve AS5600'ler oda sıcaklığında, kablo uzunluğu ~20cm.

DENENENLER (sonuç yok)
======================
- Teensy reset (hard, USB çekme)
- enc_disable on=0 ile encoder loop'u zorla aç
- Bridge çıkarıp sadece firmware + manuel komut → aynı sonuç
- I2C pull-up doğrulandı (PCA9548A breakout'ta dahili 4.7k, ölçüldü)
- AS5600 VCC 3.3V geliyor, GND ortak, multimetre OK
- Bir AS5600'i bench'te tek başına Teensy'ye direkt bağlayıp test
  etmedim (henüz)

SPESIFIK SORULAR
================
1. PCA9548A + AS5600 kombinasyonunda bilinen bir locking problemi var mı?
   Wire1.endTransmission() bazı durumlarda bus'ı asılı bırakıyor olabilir
   mi? Recovery kodu önerir misin?

2. AS5600 RAW_ANGLE register'ından okuma yaparken sırayla:
   - PCA kanal seç
   - AS5600'ye register pointer yaz (0x0C)
   - requestFrom 2 byte
   Bu dizide bir best-practice ihlali var mı? Bazı projelerde 0x0C yerine
   ANGLE register 0x0E kullanılıyor — fark nedir, hangisi daha güvenilir?

3. Teensy 4.0 Wire1 default clock 100 kHz. PCA9548A + 4× AS5600 zinciri
   için 100 kHz mı yoksa 400 kHz mi daha güvenli? Wire1.setClock()
   nereye konmalı?

4. Manyetik mount: AS5600 çipinin tam ortasına denk gelen mıknatıs
   (4×8mm diametrik) çelik motor miline yapıştırılmış. Çelik mil
   manyetik alanı bozuyor olabilir mi? AGC register (0x1A) okumadan
   bunu nasıl anlarım? AGC değerinin sağlıklı aralığı nedir?

5. I2C bus recovery için Teensy 4.0'da geçerli bir reset prosedürü
   önerir misin? (Pin manipülasyonu, Wire1.end() + begin() tekrar,
   PCA reset hattı kullanma vs.)

6. Eğer encoder'lar tamamen kapalı kalırsa, sadece step counter ile
   açık çevrim sürmek için hangi ekstra korumaları eklemeliyim?
   (Stall detection zaten var, başka neyi şart koşmalıyım?)

ÇIKTI FORMATI
=============
Lütfen şu sırayla cevap ver:
A) En olası kök neden (1-2 cümle, ranked: yazılım > donanım > montaj)
B) En önce denenmesi gereken 3 teşhis adımı (komut/kod örnekleriyle)
C) Tam çözüm önerisi (kod yaması + kablolama düzeltmesi varsa)
D) Eğer kalıcı çözüm zor görünüyorsa, açık çevrimle (encoder'sız)
   güvenli çalıştırma için ekstra korumalar
```

---

## Promptu kullanma notları

- Kopyalarken `KONTEKST` ile başlayıp `ÇIKTI FORMATI` ile bitir — üst-alt eksiksiz olsun.
- Karşı tarafa firmware'in tamamını vermek istersen `firmware/RobotKOL_Teensy/RobotKOL_Teensy.ino` dosyasını ek olarak gönder. Şimdiki halinde sadece kritik parça var, çoğu cevap için yeterli.
- Türkçe yazıldı; ChatGPT/Claude/Gemini Türkçe iyi anlar, çevirmeye gerek yok. Reddit/Arduino Forum için İngilizce çevirisi istersen söyle.
- Cevap geldikten sonra ne yapacağında tereddüt edersen geri getir, beraber uygulayalım.
