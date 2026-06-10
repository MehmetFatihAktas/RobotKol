# RobotKOL — Mimari Haritası

Bu doküman, RobotKOL projesinin **klasör yapısı**, **modül sorumlulukları**
ve **veri akışlarını** özetler. Geliştirici ve değerlendirici onboarding'i için
hızlı referans niteliğindedir.

## 1. Üst düzey klasör yapısı

```
RobotKOL/
├── firmware/              # Teensy 4.0 gömülü yazılım (Arduino/PlatformIO)
├── pc_host/               # Host PC kontrol katmanı (Python)
│   ├── core/              # Tekrar kullanılabilir çekirdek kütüphane
│   ├── apps/              # Çalıştırılabilir uygulamalar (entry points)
│   ├── web/               # Dashboard HTML/JS/CSS (statik web içeriği)
│   ├── tools/             # Geliştirici teşhis ve kalibrasyon araçları
│   ├── config/            # Konfigürasyon dosyaları (JSON)
│   └── requirements.txt   # Birleştirilmiş Python bağımlılıkları
├── sim/                   # Three.js tabanlı görsel simülasyon
├── scripts/               # PowerShell / Bash launcher kısayolları
├── docs/                  # Proje dokümantasyonu (mekanik, protokol, lit.)
├── reports/               # Akademik rapor materyalleri
└── archive/               # Tarihsel / kullanılmayan dosyalar (silinmeden)
```

## 2. Mimari katmanlar

```
┌─────────────────────────────────────────────────────┐
│ DONANIM                                             │
│  Teensy 4.0 + NEMA17×4 + TMC2209×4 + AS5600×4       │
│  + PCA9548A I2C mux + MG996R servo + IP kamera (TC) │
└─────────────────────────────────────────────────────┘
                       │ USB Serial (JSON)
                       ▼
┌─────────────────────────────────────────────────────┐
│ pc_host/core/comm/                                  │
│  TeensyLink — satır tabanlı JSON komut/telemetri    │
└─────────────────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│ pc_host/core/control/                               │
│  intent_controller  — IBVS hata → eklem komutu      │
│  modes              — yaw_only/follow/pan_tilt      │
│  safety             — joint limit + watchdog        │
│  wrist_leveling     — J4 otomatik telafi            │
└─────────────────────────────────────────────────────┘
                       ▲
                       │ TrackingOutput (yaw/vert/dist/roll intents)
                       │
┌─────────────────────────────────────────────────────┐
│ pc_host/core/perception/                            │
│  face_tracker       — IBVS hata + EMA filtre        │
│  mediapipe_detector — BlazeFace yüz tespiti         │
└─────────────────────────────────────────────────────┘
                       ▲
                       │ FaceObservation (bbox + keypoints)
                       │
                       │ OpenCV BGR frame
                       │
┌─────────────────────────────────────────────────────┐
│ Telefon IP Kamera (MJPEG / HTTP)                    │
└─────────────────────────────────────────────────────┘
```

## 3. pc_host/ modül sorumlulukları

### core/ (kütüphane — UI değil)

| Modül | Sorumluluk |
|---|---|
| `core/comm/teensy_link.py` | USB-Serial JSON satır I/O, son telemetri cache |
| `core/comm/protocol.py` | Komut / telemetri sabit tipleri |
| `core/control/intent_controller.py` | TrackingOutput → Teensy `move_deg` |
| `core/control/modes.py` | yaw_only / follow_xy_size / pan_tilt_reach |
| `core/control/safety.py` | Soft limit clamp + watchdog koşulları |
| `core/control/wrist_leveling.py` | J3/J2 hareketinde J4 ek telafi |
| `core/perception/face_tracker.py` | BlazeFace gözlemleri → IBVS intent'leri |
| `core/perception/mediapipe_detector.py` | MediaPipe Tasks BlazeFace sarmalayıcı |
| `core/perception/types.py` | BoundingBox, FaceObservation, TrackingOutput |
| `core/kinematics/forward.py` | Vector-link ileri kinematik |
| `core/kinematics/workspace.py` | Workspace güvenlik kontrolü |
| `core/encoder.py` | Boot-once homing + watchdog yardımcıları |

### apps/ (entry points)

| Dosya | Komut | Açıklama |
|---|---|---|
| `apps/face_tracking_demo.py` | `python -m apps.face_tracking_demo` | Otonom yüz takibi (alt subprocess) |
| `apps/manual_cli.py` | `python -m apps.manual_cli` | Düz komut satırı testi |
| `apps/manual_xbox.py` | `python -m apps.manual_xbox` | Xbox controller manuel köprü |
| `apps/safety_dashboard.py` | `python -m apps.safety_dashboard` | Web dashboard sunucusu |

### web/ (dashboard frontend)

`apps/safety_dashboard.py` HTTP sunucusu `web/` altındaki statik dosyaları
sunar: `index.html`, `app.js`, `style.css`. JS, dashboard'un REST API'sini
çağırır (`/api/state`, `/api/autonomy/start`, vs.).

### tools/ (geliştirici)

| Dosya | İşlev |
|---|---|
| `tools/cal_zero_park.py` | Boot-once homing için raw_zero kalibrasyonu |
| `tools/encoder_diag.py` | AS5600 + PCA9548A I2C tanı |
| `tools/servo_test.py` | S1/S2 servo pin testi |
| `tools/auto_diag.py` | Çalışan demo telemetri snapshot'ı |
| `tools/joint_direction_probe.py` | Eklem yön/sign kalibrasyonu |
| `tools/calibrate_joint_limits.py` | Joint limit demonstrasyon kalibrasyonu |
| `tools/tmc_health.py` | TMC2209 UART sağlık testi |
| `tools/sweep_motors.py` | Tüm motorları döndürerek mekanik test |

## 4. Veri akışı (otonom mod)

```
Frame (BGR) → MediaPipe → FaceObservation
                                │
                                ▼
            FaceTracker (EMA + hata + clamp)
                                │
                                ▼
              TrackingOutput {yaw, vertical, distance, roll}
                                │
                                ▼
       TeensyIntentController (mode-aware + safety + wrist leveling)
                                │
                                ▼
            JSON {cmd: move_deg, j: [...], v, a}
                                │
                                ▼
                          Teensy USB Serial
                                │
                                ▼
                AccelStepper / TMC2209 / MG996R servo
```

## 5. Konfig dosyaları

| Dosya | Hangi modüller okur |
|---|---|
| `pc_host/config/phone_ip_teensy.example.json` | `apps/face_tracking_demo`, `apps/safety_dashboard` |
| `pc_host/config/manual_profile.example.json` | `apps/manual_xbox` |
| `pc_host/config/encoder_calibration.json` | `core/encoder`, `apps/face_tracking_demo` |

`phone_ip_teensy.example.json` üç ana bölüm içerir:

- `camera` → IP kamera akış URL'i + decoder ayarları
- `tracking` → FaceTracker parametreleri (target, deadband, scale)
- `teensy` → Eklem ayarları (limit, sign, step, mode, wrist_leveling, sequential, head_roll_to_s1)

## 6. Bağımlılıklar (gevşek kurallar)

- `core/comm/` → bağımsız (sadece pyserial)
- `core/perception/` → opencv-python, mediapipe
- `core/control/` → core/comm, core/perception/types
- `core/kinematics/` → numpy
- `core/encoder` → bağımsız
- `apps/*` → core/* + kendi bağımlılıkları (flask veya http.server, vs.)
- `tools/*` → core/comm + opsiyonel core/encoder

`tools/` ve `apps/` BİRBİRİNİ İMPORT ETMEZ. Yalnızca `core/` üzerinden iletişim
kurulur. Bu bağımlılık tek yönlü grafiğini sağlar.

## 7. Tarihsel kararlar (kapsam dışı kalanlar)

Aşağıdaki teknolojiler önceki tasarım taslağında değerlendirilmiş, son
prototipte aktif bileşen olarak kullanılmamıştır:

- **Raspberry Pi 5** — Görüntü işleme PC'ye taşındı (kararlılık + kaynak).
- **ROS2** — Tek prototip için aşırı altyapı; PC + USB Serial yeterli.
- **ToF mesafe sensörü** — Yüz boyutu oranı ile göreli uzaklık yeterli.
- **Yerel LLM** — Komut planlaması bu prototipte hedef değil.

Bu kararlar `docs/` altındaki tarihsel notlarda korunur; aktif sistemde
kullanılmaz.

## 8. Refactor tarihçesi

| Tarih | Aşama | Açıklama |
|---|---|---|
| 2026-06-09 | İlk modülerleştirme | `pi/` → `pc_host/` (çekirdek isim) |
| 2026-06-09 | Mimari belgelendirme | Bu doküman + `pc_host/README.md` |
| 2026-06-09 | tools/config/scripts/docs/reports klasörleri | Root klasörü temizliği |
| 2026-06-09 | `pc_host/core/` modülerleştirme | comm / control / perception / kinematics ayrımı |
