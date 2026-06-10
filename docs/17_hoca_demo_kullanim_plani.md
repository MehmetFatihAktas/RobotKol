# RobotKOL Hoca Demo Kullanim Plani

Bu plan, robot kolu aci hatasi yapmadan ve beklenmeyen hareket uretmeden
gostermek icin kullanilacak guvenli sirayi tarif eder.

## 1. Baslamadan once

- Robotu mekanik referans poza yakin konuma getir.
- Telefon IP kamera uygulamasini ac.
- PC ve telefon ayni agda olsun. Telefon hotspot acabilir; PC bu hotspota
baglanirsa demo daha kontrollu olur.
- Teensy USB kablosu PC'ye takili olsun.
- Step motor gucu 15 V civarinda, batarya 10 V altina dusmeyecek durumda olsun.
- S2 servo kullanilmayacak. Aktif servo S1, firmware tarafinda Teensy pin 14.

## 2. Kod dogrulama

Demo oncesi repo kokunden:

```powershell
python pc_host\tools\self_test.py
python -m compileall -q pc_host
```

Beklenen sonuc:

```text
autonomy self-test ok
```

## 3. Dashboard'u ac

```powershell
.\start_safety_dashboard.ps1
```

Tarayici adresi:

```text
http://127.0.0.1:8790
```

Dashboard'da once Teensy baglantisini kontrol et. Telemetri gelmeden otonom
baslatma.

## 4. Kamerayi robotsuz test et

Telefon IP kamera URL ornegi:

```text
http://192.168.1.64:8080/video
```

Once preview mod:

```powershell
.\start_autonomy_phone_preview.ps1 http://192.168.1.64:8080/video
```

Yuz kutusu stabil gorunmeli. `LOST` sik oluyorsa isik, telefon acisi veya IP
kamera baglantisi duzeltilmeli.

## 5. Otonom demo

Otonom icin tercih edilen yol dashboard'daki BASLAT / DURDUR butonlaridir.
CLI ile baslatmak gerekirse:

```powershell
.\scripts\run_face_tracking_win.ps1 --config .\pc_host\config\autonomy\phone_ip_teensy.example.json --camera-url "http://192.168.1.64:8080/video" --opencv-backend ffmpeg --enable-teensy --teensy-mode pan_tilt_reach --teensy-port COM5
```

Config'in guvenli davranisi:

- Baslangicta yavas warmup pozu: `J1=0, J2=-35, J3=-20, J4=-50`.
- J1 yuzun sag/sol konumunu takip eder.
- J4 yuzun yukari/asagi konumunu takip eder.
- J2 ve J3 yuz boyutu hedef orandan sapinca yakinlasma/uzaklasma icin kucuk
adimlarla hareket eder.
- S1 servo bas egimini yavasca dengeler.
- Kapatmada park pozu: `[0,0,0,0]`.

## 6. Hoca yanindayken anlatilacak net ifade

Bu sistem kapali cevrim IK degil; guvenli hizli bir gorsel servo prototipidir.
Kamera yuz merkezini, yuz boyutunu ve bas egimini olcer. PC tarafinda bu
hatalar kucuk aci adimlarina cevrilir. Teensy deterministik olarak step motor
ve servoya uygular. Encoderlar boot aninda referans icin kullanilir; surekli
encoder takibi I2C kilitlenmesi riskinden dolayi bu prototipte kapali tutulur.

## 7. Yapilmamasi gerekenler

- `home` komutunu fiziksel homing sanma; sadece step sayacini sifirlar.
- Demo sirasinda limit override acma.
- CLI'dan buyuk `move_deg` komutlari verme.
- Kamera preview stabil olmadan otonom baslatma.
- Robot referans pozdan cok uzakta ise boot-once homing'e guvenme.
