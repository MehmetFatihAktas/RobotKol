# pc_host — Host PC Kontrol Katmanı

Bu klasör RobotKOL'un host PC tarafındaki tüm Python kodunu içerir.
Mimari özet için ana repo kökündeki [ARCHITECTURE.md](../ARCHITECTURE.md)
dosyasına bakın.

## Klasör yapısı

```
pc_host/
├── core/                Tekrar kullanılabilir kütüphane (UI değil)
│   ├── comm/            Teensy USB Serial JSON iletişim
│   ├── control/         IBVS intent → eklem komutu (kontrol mantığı)
│   ├── perception/      Yüz tespit + tracker + intent üretimi
│   ├── kinematics/      Vector-link ileri kinematik + workspace
│   └── encoder.py       Boot-once homing yardımcıları
│
├── apps/                Çalıştırılabilir uygulamalar (entry points)
│   ├── safety_dashboard.py    Web tabanlı kontrol paneli
│   ├── face_tracking_demo.py  Otonom yüz takibi
│   ├── manual_cli.py          Komut satırı testi
│   └── manual_xbox.py         Xbox kontrol köprüsü
│
├── dashboard/           Frontend (index.html, app.js, style.css)
├── tools/               Geliştirici teşhis/kalibrasyon araçları
├── config/              JSON konfigürasyon dosyaları
└── requirements.txt     Python bağımlılıkları
```

## Hızlı başlangıç

### Dashboard sunucusunu başlat

Repo kökünden:

```powershell
.\start_safety_dashboard.ps1
```

veya doğrudan:

```powershell
python pc_host\apps\safety_dashboard.py
```

Tarayıcıdan `http://127.0.0.1:8790` adresini açın.

### Otonom yüz takibi (CLI)

```powershell
python pc_host\apps\face_tracking_demo.py --config pc_host\config\autonomy\phone_ip_teensy.example.json --teensy-port COM5
```

### Manuel test

```powershell
# Komut satırı
python pc_host\apps\manual_cli.py --port COM5

# Xbox controller
python pc_host\apps\manual_xbox.py --profile pc_host\config\manual_profile.example.json
```

### Geliştirici araçları (tools/)

```powershell
# Boot-once homing referans kalibrasyonu (robot dik pozdayken)
python pc_host\tools\cal_zero_park.py --port COM5

# Encoder I2C tanı
python pc_host\tools\encoder_quick_diag.py --port COM5

# Servo pin testi
python pc_host\tools\servo_pin_test.py --port COM5

# Eklem yön sign kalibrasyonu (interaktif)
python pc_host\tools\joint_direction_probe.py --port COM5
```

## Modül bağımlılıkları (tek yönlü)

```
apps/* → core/comm + core/perception + core/control + core/kinematics + core/encoder
tools/* → core/comm + core/encoder (opsiyonel)
core/control → core/perception/types
core/perception → core/perception (kendi içinde)
core/comm → bağımsız (sadece pyserial)
core/kinematics → numpy (bağımsız)
core/encoder → bağımsız
```

`tools/` ve `apps/` birbirini import etmez. `core/` modülleri birbirine yatay
import yapmaz; sadece `types` ortak.

## Konfigürasyon dosyaları

| Dosya | İçerik |
|---|---|
| `config/autonomy/phone_ip_teensy.example.json` | Kamera + tracking + Teensy ayarları |
| `config/autonomy/encoder_calibration.json` | raw_zero_deg + gearbox ratio |
| `config/manual_profile.example.json` | Xbox manual modu profil |

Dashboard'un "Otonom Ayarlar" panelinden çoğu Teensy/tracking değeri canlı
düzenlenebilir.

## Import deseni

`apps/` ve `tools/` scriptleri çalıştırıldığında `core/` modülünü mutlak
yolla bulabilmek için aşağıdaki bootstrap ile başlar:

```python
import sys
from pathlib import Path

_PC_HOST = Path(__file__).resolve().parent.parent  # pc_host/
if str(_PC_HOST) not in sys.path:
    sys.path.insert(0, str(_PC_HOST))

from core.comm.teensy_link import TeensyLink
from core.encoder import EncoderCalibration
# ...
```

`pc_host/` paket gibi kullanılır; alt klasörlerinde `__init__.py` mevcuttur.
