# RobotKOL Face Tracking

Bu klasor, aktif PC tabanli yuz takip akisi icin model ve log dosyalarini
tutar. Calisan Python uygulamalari artik `pc_host/apps/` altindadir.

## Model

Sistem MediaPipe Tasks Face Detector / BlazeFace short-range modelini kullanir.
Model dosyasi repo icinde burada tutulur:

```powershell
pc_host\autonomy\models\blaze_face_short_range.tflite
```

Detector varsayilan olarak bu dosyayi okur. Dosya yoksa internetten yeniden
indirmeyi dener.

## Preview, robotsuz

Telefon IP kamera acikken once robotsuz goruntu ve yuz algilama denenir:

```powershell
.\scripts\run_face_tracking_win.ps1 --config .\pc_host\config\autonomy\phone_ip_teensy.example.json --camera-url "http://PHONE_IP:8080/video" --opencv-backend ffmpeg
```

Bu modda Teensy'ye komut gitmez. Ekranda yuz merkezi, hata ve intent degerleri
gosterilir.

## Otonom, Teensy aktif

Robot hareket ettirilecekse dashboard uzerinden baslatmak daha guvenlidir.
Dogru varsayilan config:

```powershell
pc_host\config\autonomy\phone_ip_teensy.example.json
```

Dogudan CLI ile calistirmak gerekirse:

```powershell
.\scripts\run_face_tracking_win.ps1 --config .\pc_host\config\autonomy\phone_ip_teensy.example.json --camera-url "http://PHONE_IP:8080/video" --opencv-backend ffmpeg --enable-teensy --teensy-mode pan_tilt_reach --teensy-port COM5
```

## Intent anlamlari

- `yaw_intent`: yuz sag/sol hatasi, J1 taban yaw komutuna donusur.
- `vertical_intent`: yuz yukari/asagi hatasi, J4 pitch komutuna donusur.
- `distance_intent`: yuz kutusu hedef orandan kucukse yaklasma, buyukse uzaklasma istegidir.
- `roll_intent`: bas egimi, aktif S1 servosunu yavasca dondurur.
- `LOST_HOLD` veya `LOST`: robot hedefi takip etmez, mevcut pozisyonu korur.

## Sunum oncesi not

Otonom config su an dusuk hiz, dar J3 limiti, S2 disabled ve boot-once encoder
homing varsayimi ile hazirlanmistir. Robot referans poza yakin baslatilmali ve
once preview denenmeden otonom baslatilmamalidir.
