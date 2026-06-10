# RobotKOL - Karar ve Uygulama Plani

Bu dokuman, otonom Face-VESA gecisi icin danisma cevabini karar kayitlarina,
zorunlu veri ihtiyaclarina ve ilk uygulanacak is paketlerine indirger.

Kaynaklar:

- `08_otonom_face_vesa_yol_haritasi.md`
- `09_danisma_promptu.md`
- `10_danisma_cevap_sablonu.md`

## 1. Karar Ozeti

### K-001 - Mimari ayrim

Karar: Raspberry Pi algilama, karar verme, FK/IK, ust seviye guvenlik ve
loglama katmani olacak. Teensy deterministik motor hareketi, encoder takibi,
watchdog, fault ve park/hold gibi dusuk seviye guvenlik davranislarini
yurutmeye devam edecek.

Gerekce: Kamera, ToF, yuz takip ve kinematik planlama Pi tarafinda daha esnek
gelistirilir. Step pulse uretimi ve motor zamanlamasi Teensy tarafinda daha
deterministiktir.

### K-002 - V1 yazilim platformu

Karar: Ilk otonom prototip ROS2'siz, moduler Python paketleriyle kurulacak.
ROS2 daha sonra RViz, rosbag, URDF, MoveIt veya cok node ihtiyaci netlesirse
eklenecek.

Gerekce: Mevcut repo zaten Pi -> Teensy JSON seri protokolune sahip. Ilk amac
algoritma ve guvenlik davranisini hizli dogrulamaktir.

### K-003 - Kamera varsayimi

Karar: "Raspberry Pi Module 3 kamera" ifadesi simdilik tek Raspberry Pi Camera
Module 3 olarak kabul edilecek. Hedef gercekte 3 ayri kamera ise bu karar
yeniden acilacak.

Risk: Uc kamera kullanimi capture, senkronizasyon, CPU yuk, bant genisligi ve
kalibrasyon planini degistirir.

### K-004 - Kinematik model

Karar: Ilk model J1 yaw + J2/J3/J4 planar pitch varsayimi uzerine kurulacak.
Ilk IK analitik olacak. Sayisal IK yalnizca mekanik offsetler veya limitler
analitik cozumle yeterince iyi cozulmezse ikinci asama iyilestirmesi olarak
eklenecek.

Gerekce: Ekran/tablet tasima hedefi tam 6D endustriyel pose kontrolu
gerektirmiyor. 4 DOF ile yuz kadraji, mesafe ve ekran pitch yonelimi ilk surum
icin yeterli kabul edilir.

### K-005 - Gercek robot hareket kapisi

Karar: Fail-safe mekanik davranis, dusuk hiz sinirlari, fiziksel E-stop veya
esdeger durdurma mekanizmasi, park pozu ve watchdog davranisi dogrulanmadan
insan yakininda otonom gercek robot hareketi yapilmayacak.

Gerekce: Bu proje yuz takipten once uc yuk tasiyan, insan yakininda calisan bir
robot guvenligi problemidir.

## 2. Kritik Guvenlik Kararlari

### G-001 - Watchdog davranisi

Mevcut durum: Teensy 500 ms komut alamazsa motorlari durdurup disable yapiyor.

Karar: Face-VESA modunda komut zaman asimi icin varsayilan davranis
`soft_stop + hold` olmalidir. `disable` yalnizca kol mekanik olarak parkta,
fren devrede veya kullanici bilincli olarak motorlari serbest birakmak
istediginde kullanilmalidir.

Kabul kriteri:

- Komut kopunca kol kontrolsuz dusmemeli.
- Telemetride timeout/fault durumu gorulmeli.
- Yeni otonom hareket komutu fault temizlenmeden kabul edilmemeli.

### G-002 - Ani guc kesilmesi

Karar: Ani guc kesilmesinde yazilim tek basina yeterli kabul edilmeyecek.
Step motor hold torque guc kesilince kaybolur.

Gerekli onlemlerden en az biri secilip dogrulanmali:

- Mekanik park destegi veya cradle
- J2/J3 icin normalde kilitli fren
- Counterbalance yay veya gazli amortisor
- Low-voltage detection + guc dusmeden once park/fren tetikleme
- Pi/Teensy icin kisa sureli mantik besleme tamponu
- Motor gucunu park edecek kadar tasiyabilen UPS

Kabul kriteri:

- Enerji kesilince kol insanin ustune veya tablet/monitor uzerine kontrolsuz
  dusmez.
- En kotu acida ve dummy payload ile enerjisiz geri surulme testi yapilir.

### G-003 - Insan yakininda calisma

Karar: Kamera ve ToF guvenlik sensoru olarak kabul edilmeyecek. ToF sadece
kontrol girdisi ve ek koruma sinyali olarak kullanilacak.

Baslangic limitleri:

- Gercek robot ilk testlerinde maksimum joint speed: 2-5 deg/s
- Baslangic maksimum cartesian speed: 5-10 mm/s
- Distance deadband: 30-50 mm
- Face lost durumunda 0.5 s icinde yeni hareket komutu durdurulur
- Multiple face veya dusuk confidence durumunda hold/freeze

### G-004 - Payload siniri

Karar: Telefon/tablet/monitor tasima karari payload agirligi, agirlik merkezi,
link uzunluklari ve en kotu moment hesabi yapilmadan verilmeyecek.

Kabul kriteri:

- J2 ve J3 icin en kotu statik moment hesabi yapilir.
- Dummy payload ile dusuk hiz testleri tamamlanmadan gercek cihaz takilmaz.

## 3. Kinematik ve Kalibrasyon Varsayimlari

### Model

Ilk FK/IK modeli:

- J1: dikey yaw
- J2: shoulder pitch
- J3: elbow pitch
- J4: wrist/screen pitch
- End-effector: tablet/telefon/VESA merkez noktasi
- Kamera ve ToF: end-effector frame'ine sabit offset ile bagli

### Ilk analitik IK akisi

1. Hedef ekran merkezi base frame'inde `x, y, z` olarak verilir.
2. `J1 = atan2(y, x)` ile yaw cozulur.
3. Hedef planar duzleme `r = sqrt(x^2 + y^2)` ve `z` olarak indirgenir.
4. Tool/screen offset cikarilarak wrist center hesaplanir.
5. J2/J3 iki link planar IK ile cozulur.
6. `J4 = pitch_target - J2 - J3 + offset` ile ekran/kamera pitch korunur.
7. Cozum joint limit, workspace, platform ve carpismaya karsi kontrol edilir.

### Sayisal IK kapisi

Sayisal IK ancak su kosullardan biri gerceklesirse eklenecek:

- Link eksenleri ideal planar degilse
- Kamera/tablet offsetleri analitik cozumde kararsizlik olusturursa
- Joint limitler analitik branch secimini yetersiz birakirsa
- Tablet/monitor carpismasi daha ayrintili optimizasyon gerektirirse

## 4. Zorunlu Veri Formu

Bu form doldurulmadan FK/IK, park ve gercek robot otonom hareketi
uygulanmayacak.

### 4.1 Platform ve koordinat sistemi

- Platform boyutu: 500 mm x 500 mm
- Platform koordinat merkezi:
- +X yonu:
- +Y yonu:
- +Z yonu:
- J1 taban ekseni platformdaki x,y konumu:
- J1 taban yuksekligi:
- Robotun on yonu:

### 4.2 Link ve mount olculeri

- J1 -> J2 yatay offset:
- J1 -> J2 dikey offset:
- J2 -> J3 link uzunlugu:
- J3 -> J4 link uzunlugu:
- J4 -> ekran/tablet merkez offset'i:
- J4 -> kamera optik merkez offset'i:
- J4 -> ToF merkez offset'i:
- ToF bakis yonu:
- Kamera bakis yonu:

### 4.3 Eklem tanimlari

Her eklem icin doldurulacak:

```text
joint:
  name:
  zero_pose_description:
  positive_direction:
  soft_min_deg:
  soft_max_deg:
  hard_min_deg:
  hard_max_deg:
  gear_ratio:
  microsteps:
  steps_per_deg:
  encoder_mux_channel:
  encoder_raw_zero:
  encoder_sign:
  homing_method:
```

### 4.4 Payload

- Telefon/tablet/monitor modeli:
- Cihaz agirligi:
- Mount agirligi:
- Toplam payload agirligi:
- Payload agirlik merkezi:
- Ekran boyutlari:
- Kablo cekme/surtunme riski:
- J2 en kotu moment:
- J3 en kotu moment:

### 4.5 Park ve fail-safe

- Park joint pozu:
- Park ara pozu 1:
- Park ara pozu 2:
- Parkta mekanik destek var mi:
- Parkta motor disable edilebilir mi:
- Fren/counterbalance var mi:
- Enerjisiz geri surulme testi sonucu:
- Fiziksel E-stop var mi:

## 5. Protokol Kararlari

Mevcut JSON satir protokolu korunacak. Yeni komutlar geriye donuk uyumlu
sekilde eklenecek; mevcut `move_deg`, `stop`, `hold`, `en`, `diag` komutlari
ilk testlerde kullanilmaya devam edebilir.

### Onerilen yeni komutlar

```json
{"cmd":"heartbeat","seq":1001,"mode":"auto","t_ms":123456}
{"cmd":"get_state","seq":1002}
{"cmd":"target_joint","seq":1003,"q_deg":[0,0,0,0],"v_deg_s":[5,5,5,5],"a_deg_s2":[20,20,20,20],"hold":true}
{"cmd":"soft_stop","seq":1004,"reason":"face_lost","hold":true}
{"cmd":"estop","seq":1005,"reason":"user_button"}
{"cmd":"park","seq":1006,"profile":"normal","hold_after":false}
{"cmd":"set_safety","seq":1007,"watchdog_ms":500,"timeout_action":"soft_stop_hold"}
{"cmd":"clear_fault","seq":1008}
```

### Onerilen telemetri alanlari

```json
{
  "type": "state",
  "schema": 1,
  "t_ms": 123456,
  "seq_ack": 1003,
  "state": "MOVING",
  "mode": "AUTO",
  "moving": true,
  "homed": true,
  "parked": false,
  "enabled": true,
  "hold": true,
  "cmd_age_ms": 42,
  "watchdog_ms": 500,
  "q_cmd_deg": [0, 25, -40, 15],
  "q_step_deg": [0, 24.8, -39.9, 15.1],
  "q_enc_deg": [0.1, 24.7, -40.2, 15.0],
  "q_err_deg": [0.1, -0.1, -0.3, -0.1],
  "encoder_valid": [true, true, true, true],
  "following_error": [false, false, false, false],
  "driver_fault": [false, false, false, false],
  "undervoltage": false,
  "fault": false,
  "fault_code": "NONE"
}
```

### Fault kapilari

- `abs(q_err_deg[i]) > threshold` ise `soft_stop`, fault latch ve autonomy off.
- `cmd_age_ms > watchdog_ms` ise `soft_stop_hold`.
- `fault=true` iken yeni otonom hareket kabul edilmez.
- `estop` seri komutu fiziksel E-stop yerine gecmez.

## 6. Ilk Is Paketleri

### WP0 - Mekanik ve Guvenlik Veri Toplama

Amac: Robot hareketinden once mekanik riskleri sayisal ve test edilebilir hale
getirmek.

Ciktilar:

- Bolum 4 veri formu doldurulmus olacak.
- Payload moment hesabi yapilacak.
- Enerjisiz geri surulme testi planlanacak ve sonucu kaydedilecek.
- Park pozunun mekanik destekli olup olmadigi belirlenecek.

Kabul kriteri:

- J2/J3 en kotu moment hesabi yoksa WP1 disindaki uygulama islerine gecilmez.
- Dummy payload olmadan gercek telefon/tablet/monitor test edilmez.

### WP1 - Teensy Guvenlik Davranisi Tasarimi

Amac: Mevcut watchdog davranisini VESA moduna uygun hale getirecek davranis
tasarimini netlestirmek.

Ciktilar:

- `COMMS_TIMEOUT -> soft_stop_hold` durum gecisi tanimlanacak.
- `disable` icin izin verilen durumlar listelenecek.
- `soft_stop`, `hold`, `estop`, `park`, `fault` durumlari ayrilacak.

Kabul kriteri:

- Komut kopmasi motor disable ile sonuclanmayacak.
- Fault temizleme ve tekrar enable davranisi karar seviyesinde net olacak.

### WP2 - Protokol Revizyon Taslagi

Amac: Mevcut JSON protokolunu bozmadan Face-VESA icin gerekli komut ve
telemetri alanlarini tanimlamak.

Ciktilar:

- Yeni komut listesi ve alanlari dokumante edilecek.
- Telemetri `state`, `fault`, `moving`, `parked`, `q_err_deg`, `cmd_age_ms`
  alanlarini kapsayacak.
- `seq`/ack davranisi ve timeout notlari eklenecek.

Kabul kriteri:

- Mevcut manuel kontrol komutlari geriye donuk calismaya devam edecek.
- Yeni protokol once Teensy simule edilerek veya kuru calisma ile test edilecek.

### WP3 - Windows Robotsuz Vision Test Plani

Amac: Robot hareketi olmadan yuz takip, filtre, deadband ve log/replay
pipeline'ini dogrulamak.

Ciktilar:

- OpenCV webcam input plani.
- Face detector cikti semasi: timestamp, bbox, center, score, face_size.
- Log output semasi: face state, fused distance, desired_delta, behavior state.
- Multiple face, face lost ve dusuk confidence davranislari.

Kabul kriteri:

- Yuz yokken hareket hedefi uretilmez.
- Multiple face durumunda hedef degisimi kararsiz olmaz; freeze/hold uretilir.
- Kucuk yuz hareketlerinde deadband nedeniyle komut uretilmez.

### WP4 - FK/IK Simulasyon Hazirligi

Amac: Olculer geldikten sonra analitik IK ve workspace limitlerini robot
hareketi olmadan test etmek.

Ciktilar:

- Robot model parametre dosyasi taslagi.
- FK/IK unit test senaryolari.
- Platform/workspace limit kontrolleri.
- Park sekansi simulasyon kontrol listesi.

Kabul kriteri:

- `FK(IK(target))` hatasi kabul sinirlari icinde olacak.
- Joint limit veya platform disi hedefler reddedilecek.
- Park ara pozlari carpismasiz gorulecek.

### WP5 - Pi Kamera/ToF Entegrasyon Plani

Amac: Pi uzerinde Picamera2, VL53L1X ve Teensy telemetrisini zaman damgali
sekilde birlestirecek veri akisini tanimlamak.

Ciktilar:

- Picamera2 capture modu ve FPS hedefi.
- VL53L1X okuma frekansi ve valid/invalid kurallari.
- ToF + face fusion kurallari.
- CPU sicakligi/throttling ve loglama kontrolleri.

Kabul kriteri:

- ToF invalid iken ileri/geri hareket hedefi uretilmez.
- Face bbox ToF ekseninden uzaksa ToF agirligi dusurulur.
- Frame ve ToF timestamp'leri loglanir.

## 7. Test ve Kabul Kontrol Listesi

### Markdown kontrolu

- [ ] Dokuman ham danisman cevabini tekrar etmiyor; karar ve is paketlerine
  indirgenmis.
- [ ] Kaynak dokumanlar belirtilmis.
- [ ] WP0-WP5 sirasi guvenlik oncelikli.
- [ ] Dosya ASCII karakterlerle yazilmis.

### Icerik kontrolu

- [ ] Pi/Teensy sorumluluk ayrimi var.
- [ ] ROS2 sonraki faz olarak kaydedildi.
- [ ] Watchdog `disable` riski karar olarak kaydedildi.
- [ ] Ani guc kesilmesi icin yazilim yeterli degil karari var.
- [ ] Kinematik veri formu var.
- [ ] Protokol taslagi var.

### Guvenlik kontrolu

- [ ] Fail-safe kapisi gecilmeden insan yakininda otonom robot hareketi yok.
- [ ] Dummy payload testi gercek cihazdan once geliyor.
- [ ] Yuz kaybi ve multiple face hareketi durduruyor.
- [ ] ToF tek basina guvenlik sensoru kabul edilmiyor.

## 8. Uygulama Sirasi

1. Bu dokumani kabul et.
2. WP0 veri formunu gercek olculerle doldur.
3. WP1 watchdog/hold tasarimini firmware degisikligi icin netlestir.
4. WP2 protokol revizyonunu `03_pc_host_teensy_protokol.md` icin hazirla.
5. WP3 Windows robotsuz vision prototipini planla.
6. WP4 FK/IK simulasyonunu olculer geldikten sonra baslat.
7. WP5 Pi kamera/ToF entegrasyonunu gercek Pi ortaminda uygula.

