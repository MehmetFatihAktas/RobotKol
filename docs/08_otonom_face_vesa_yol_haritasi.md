# RobotKOL - Otonom Face-VESA Yol Haritasi

Bu dokuman, mevcut RobotKOL reposundaki Pi -> Teensy mimarisini bozmadan
robot kolun gripper yerine telefon/tablet/monitor tasiyan otonom yuz takip
sistemine evrilmesi icin hazirlandi.

Kritik varsayim: "Raspberry Pi Module 3 kamera" ifadesi tek adet Raspberry Pi
Camera Module 3 olarak yorumlandi. Eger hedef uc ayri kamera ise kamera
capture, senkronizasyon, bant genisligi ve kalibrasyon plani ayrica
genisletilecek.

## Mevcut Repo Gercekleri

- Ust beyin Raspberry Pi, gercek zamanli motor katmani Teensy 4.0.
- Pi ile Teensy arasinda USB-Serial satir bazli JSON protokolu var.
- Teensy su anda `move`, `move_deg`, `servo`, `en`, `stop`, `home`, `hold`,
  `hold_axes`, `scan_i2c`, `diag`, `set_current`, `tmc_status` komutlarini
  isliyor.
- 4 adet step ekseni var: J1 taban yaw, J2 omuz, J3 dirsek, J4 on kol/bilek
  pitch grubu. J5/J6 servo olarak dokumante edilmis; gripper iptal edilecegi
  icin J6 artik mekanik gripper degil.
- Step donusumu firmware tarafinda su an ortak: 200 step/rev, 16 microstep,
  28.4:1 gearbox, yaklasik 252.44 microstep/degree.
- Encoderlar Teensy tarafinda PCA9548A uzerinden AS5600, kanallar 1,2,4,6.
- VL53L1X ToF repo kararina gore Teensy'de degil, Raspberry Pi I2C bus'inda.
- Telemetri 20 Hz: `enc_deg`, `pos_steps`, `joint_deg`, `en`.
- Mevcut watchdog: Teensy 500 ms komut alamazsa stepperlari durdurup enable'i
  kapatiyor.
- Windows tarafinda manuel test icin `pygame` tabanli Xbox bridge ve COM port
  autodetect akisi var.

Bu gerceklerden cikan ana karar: yuz algilama, ToF okuma, hedef pozisyon
hesabi, ileri/geri kinematik ve davranis planlama Pi/Linux tarafinda kalmali.
Teensy sadece limitli, watchdog'lu, deterministik eklem hedeflerini calistirmali.

## Hedef Davranis

Sistem bilgisayar basindaki kullanicinin yuzunu takip edecek ve telefon/tablet
tasiyici ekranin konumunu kullanicinin ayarladigi mesafe ve kadraj merkezine
gore otonom ayarlayacak.

Algoritmanin kontrol ettigi ana hatalar:

- Yatay hata: yuz merkezi goruntunun saginda/solunda mi?
- Dikey hata: yuz merkezi goruntunun ustunde/altinda mi?
- Mesafe hatasi: ToF veya yuz olceginden olculen mesafe hedef mesafeden uzak mi?
- Guven hatasi: yuz kayboldu mu, birden fazla yuz var mi, ToF gecersiz mi?

Sistem dogrudan ani hedeflere ziplamayacak. Tum hedefler filtre, deadband,
ivme/hiz limiti, eklem limiti ve calisma alani kontrolunden gececek.

## Onerilen Yazilim Mimarisi

Ilk etap ROS2 sart degil. Repo zaten ROS2 mimarisi taslagi tasiyor, ancak
algoritmayi hizli dogrulamak icin once ROS'suz Python paketleriyle ilerlemek
daha saglam olur. ROS2'ye gecis daha sonra ayni siniflar node icine alinarak
yapilir.

Onerilen klasor:

```text
pc_host/autonomy/
  app_face_vesa.py          # ana uygulama
  camera/
    base.py                 # ortak CameraSource arayuzu
    opencv_webcam.py         # Windows/Linux USB webcam test
    picamera2_source.py      # Raspberry Pi Camera Module 3
  vision/
    face_detector.py         # MediaPipe/OpenCV tabanli yuz cikisi
    face_tracker.py          # hedef secimi, kayip takip, filtre
  sensors/
    tof_vl53l1x.py           # Pi I2C ToF okuyucu
    tof_mock.py              # Windows/simulasyon
  model/
    robot_model.py           # linkler, limitler, frame tanimlari
    kinematics.py            # FK/IK
    calibration.py           # encoder zero, camera intrinsics/extrinsics
  control/
    visual_servo.py          # yuz/mesafe hatasi -> hedef end-effector pose
    planner.py               # pose -> eklem hedefleri, limit/ivme clamp
    safety.py                # e-stop, lost-face, tof invalid, workspace guard
    parking.py               # guvenli park sekansi
  io/
    teensy_client.py         # mevcut teensy_link uzerinden daha guvenli istemci
    logger.py                # csv/jsonl log
  config/
    robot_model.example.json
    face_vesa.example.json
```

## Veri Akisi

```text
Camera frame
  -> face detector
  -> face tracker / filter
  -> face observation: bbox, center_px, confidence, optional landmarks

ToF
  -> distance_mm, validity, timestamp

Face observation + ToF + calibration
  -> visual servo error
  -> target end-effector pose in base frame
  -> inverse kinematics
  -> joint target degrees
  -> safety clamp and rate limit
  -> Teensy move_deg

Teensy telemetry
  -> joint_deg, enc_deg, enabled
  -> planner feedback, fault detection, logging
```

## Algoritma Fazlari

### Faz 1 - Windows kamera ile yalniz goruntu dogrulama

Amac robotu oynatmadan algoritmanin yuz cikisini dogrulamak.

- OpenCV `VideoCapture` ile PC kamerasi okunur.
- MediaPipe Face Detector veya OpenCV DNN ile yuz bbox ve keypoint alinir.
- Ekranda debug overlay gosterilir: bbox, merkez hatasi, confidence, FPS.
- Yuz yoksa `LOST_FACE`; birden fazla yuz varsa en kararli/merkeze yakin hedef.
- Cikis: `FaceObservation` kaydi ve JSONL log.

Basari kriteri:

- 20 FPS civari kararlilik.
- Yuz merkezi gurultusu filtre sonrasi dusuk.
- Arkaya yaslanma, saga/sola kayma, yaklasma/uzaklasma davranislari logda net.

### Faz 2 - ToF'suz sanal mesafe tahmini

Amac Windows ortaminda derinlik sensori olmadan kontrol mantigini test etmek.

- Mesafe icin yuz bbox genisligi veya kullanici tarafindan verilen mock slider
  kullanilir.
- Hedef mesafe `target_distance_mm`, tolerans `distance_deadband_mm`.
- Cikis hala robota gitmez, sadece hedef ekran/uc efektor pozisyonu simule edilir.

Basari kriteri:

- Yaklasma durumunda sistem geri gitme hedefi uretir.
- Uzaklasma durumunda sistem ileri gitme hedefi uretir.
- Sag/sol/yukari/asagi hareketler eksen isaretleriyle tutarlidir.

### Faz 3 - Robot modeli ve kinematik

Amac Pi tarafinda ileri ve geri kinematigi netlestirmek.

Gerekli karar:

- Bu kol icin en pratik model J1 yaw + J2/J3/J4 planar pitch koldur.
- Tablet/telefon tasiyici merkezini end-effector frame'i kabul ederiz.
- Kamera ve ToF, end-effector'a sabit offset ile baglidir.

Ilk IK yaklasimi:

1. Hedef ekran merkezi base frame'inde `x,y,z` olarak belirlenir.
2. J1 = atan2(y, x).
3. Omuz-duzleminde hedef `r,z` noktasina indirgenir.
4. J2/J3 iki link analitik IK ile cozulur.
5. J4, tabletin kameraya/yuze bakma egimini korumak icin `pitch_target - J2 - J3`
   olarak hesaplanir.
6. Cozum eklem limitleri, mekanik carpismalar ve 50x50 cm platform sinirlariyla
   kontrol edilir.

Alternatif:

- Mekanik eksenler tam planar degilse veya VESA offset buyukse sayisal IK
  gerekir. Bu durumda SciPy least-squares veya kendi Levenberg-Marquardt
  cozucumuz kullanilir.

Basari kriteri:

- FK(IK(target)) hatasi mm seviyesinde kabul edilebilir.
- Eklem limitlerine yakin noktalarda sistem hedefi yumusak kirpar.
- Tekil nokta ve carpismaya giden hedefler reddedilir.

### Faz 4 - Teensy ile kuru calisma

Amac robotu otonoma acmadan Pi -> Teensy emir zincirini guvenli hale getirmek.

- `teensy_link.py` uzerine sira numarali komut, ack timeout ve reconnect eklenir.
- `move_deg` sadece rate-limit edilmis hedefler icin kullanilir.
- Her hareketten once motor enable, her durusta `hold` veya kontrollu `stop`.
- Telemetri ile `enc_deg - joint_deg` farki izlenir.

Basari kriteri:

- 10 dakika kuru calismada seri kopma yok.
- Komut yaslandiginda veya yuz kayboldugunda robot hedef dondurur.
- Encoder sapmasi esik ustune cikarsa otonom kapatilir.

### Faz 5 - Raspberry Pi Linux entegrasyonu

Amac Windows'ta dogrulanan pipeline'i Pi uzerinde gercek kamera ve ToF ile
calistirmak.

- Pi Camera Module 3 icin Picamera2/libcamera tabanli capture.
- VL53L1X Pi I2C uzerinden okunur.
- Kamera ve ToF timestamp'leri ayni kontrol dongusunde birlestirilir.
- Sistem `systemd` servisi olarak acilabilir hale getirilir.

Basari kriteri:

- Pi'de 15-30 FPS arasi yuz takibi.
- ToF 20 Hz civari kararli veya zaman damgali daha dusuk frekans.
- CPU sicakligi ve throttling kontrol altinda.

### Faz 6 - Otonom kapali cevrim

Amac kullanicinin hareketini takip ederken ekran tasiyicinin stabil kalmasi.

Kontrol onerisi:

- Yatay/dikey goruntu hatasinda deadband kullan.
- Mesafe hatasinda daha buyuk deadband kullan, cunku ToF ve yuz bbox gurultulu.
- Kucuk hatalarda hareket etme; kullanicinin mikro hareketlerini takip etmeye
  calisma.
- Buyuk hatalarda hedefi hiz limitli degistir.
- Yuz kaybolursa son hedefi tut, 1-2 saniye sonra park-oncesi guvenli bekleme
  pozuna gec, uzun kayipta otonomu kapat.

Basari kriteri:

- Kullanici arkaya yaslaninca ekran kontrollu yaklasir.
- Kullanici yaklasinca ekran kontrollu uzaklasir.
- Kullanici sag/sola kayinca kadraj tekrar merkeze gelir.
- Robotta titresim veya surekli avlanma olmaz.

## Guvenli Park ve Guc Kesilmesi

Onemli: Ani enerji kesilince motorlardan guc alan bir kolun yazilimla kendini
park etmesi fiziksel olarak garanti edilemez. Step motor tutma torku guc
kesilince kaybolur. Bu nedenle guvenli park iki katmanli tasarlanmalidir.

### Yazilim kontrollu kapatma

- Kullanici kapatma butonu, uygulama cikisi veya OS shutdown yakalanir.
- Pi `park` sekansi baslatir.
- Teensy kontrollu hiz/ivme ile park pozuna gider.
- Encoder telemetrisiyle park pozuna varildigi dogrulanir.
- Sonra motorlar ya dusuk akim hold'a alinir ya da mekanik kilit devreye girer.
- En son Pi kapanir.

### Ani guc kaybi icin donanim gereksinimi

Bu hedef icin en az bir tanesi gerekir:

- Pi ve Teensy'ye 5-15 saniye yetecek UPS/supercap/batarya tamponu.
- Batarya voltajini Pi'ye veya Teensy'ye bildiren low-voltage algilama.
- Motor gucu dusmeden once park komutu baslatacak guc denetimi.
- Mekanik fren, self-locking reduktor, counterbalance yay/gazli amortisor veya
  fiziksel stop.

Mevcut repo watchdog'u guzel bir haberlesme guvenligi sagliyor, fakat
watchdog'un `en=0` yapmasi yercekimi altinda kolu serbest birakabilir. Otonom
VESA modunda "komut yoksa motoru sal" davranisi tekrar degerlendirilmeli:

- Hafif test modunda `stop + hold` tercih edilebilir.
- E-stop'ta enerji kesilecekse mekanik dusme onlemi sarttir.
- Low-battery durumunda `park` her zaman `en=0`'dan once gelmelidir.

## Teensy Tarafinda Onerilen Ek Protokol

Mevcut protokole zarar vermeden su komutlar eklenebilir:

```json
{"cmd":"park","pose":"default"}
{"cmd":"set_joint_limits","j":[[-180,180],[-70,80],[-100,100],[-90,90]]}
{"cmd":"soft_stop"}
{"cmd":"estop"}
{"cmd":"set_zero_offsets","enc_deg":[...],"joint_deg":[...]}
{"cmd":"get_state"}
```

Telemetriye ileride su alanlar eklenebilir:

```json
{
  "fault": "",
  "cmd_age_ms": 12,
  "parked": false,
  "moving": true,
  "enc_err_deg": [0.2, -0.5, 0.1, 0.0]
}
```

## Senden Istenen Kinematik ve Donanim Bilgileri

Bu bilgiler gelmeden dogru FK/IK yazmak riskli olur.

### Mekanik olculer

- J1 taban ekseninin 50x50 cm platformdaki koordinati: x,y.
- Platformda robotun on yonu hangi taraf?
- J1 ekseninden J2 omuz eksenine yatay/dikey offset.
- J2 omuzdan J3 dirsege link uzunlugu.
- J3 dirsekten J4 bilek/on kol eksenine link uzunlugu.
- J4'ten tablet/telefon/VESA merkezine offset.
- Kamera optik merkezinin tablet merkezine gore x,y,z offset'i.
- ToF merkezinin tablet merkezine gore x,y,z offset'i ve bakis yonu.
- Tablet/telefon/monitor agirligi ve agirlik merkezinin mount'a gore konumu.
- Gripper iptalinden sonra hangi servo kalacak, hangi eksen ne is yapacak?

### Eksen tanimlari

- Her eklemin sifir acisi fiziksel olarak neresi?
- Pozitif yon hangi yonde?
- Her eklemin guvenli minimum/maksimum acisi.
- Her eklemin mekanik hard-stop acisi.
- Encoder raw degeri sifir pozunda kac?
- AS5600 ile stepper yonleri ayni mi ters mi?
- Gear ratio her eksende 28.4:1 mi, yoksa eksene gore degisiyor mu?
- Kayis/kaplin/disli boslugu var mi?

### Sensor ve kamera

- Kamera tek Pi Camera Module 3 mu, yoksa 3 adet kamera mi?
- Normal lens mi wide lens mi?
- Kamera cozunurluk/FPS hedefi.
- Kamera ekrana/tablete gore tam ortada mi, yoksa kenarda mi?
- ToF modelinin tam kart adi ve maksimum guvenilir mesafesi.
- ToF isini kullanicinin yuz/govde bolgesine bakacak mi?
- Aydinlatma kosullari ve minimum mesafe beklentisi.

### Davranis

- Hedef izleme mesafesi: ornek 600 mm, 800 mm, 1000 mm?
- Kabul edilen mesafe toleransi: ornek +/-50 mm?
- Yuz kadrajda tam merkez mi olmali, biraz ustte mi?
- Birden fazla yuzde kimi takip edecegiz?
- Yuz kaybolunca bekle mi, park mi, son pozisyonu tut mu?
- Maksimum izin verilen ekran hizi ve ivmesi.
- Kullanici manuel override ister mi?

### Guvenlik ve guc

- Ani guc kesilmesini algilayacak batarya voltaj olcumu var mi?
- Pi icin UPS/supercap veya powerbank tamponu var mi?
- Motorlar gucsuz kalinca kol mekanik olarak dusuyor mu?
- Park pozu fiziksel olarak neresi?
- E-stop butonu olacak mi, Teensy pin 20 gibi bir dijital hatta baglanacak mi?
- Kolda mekanik fren, kilit, yay veya counterbalance var mi?

## Minimum Ilk Uygulama Kapsami

Ilk calisan surum su siniri asmamalidir:

- Tek yuz.
- Tek kamera.
- ToF varsa mesafe, yoksa bbox tabanli mock mesafe.
- Kucuk hizlar.
- FK/IK simule edilip loglanmadan motor hareketi yok.
- Otonom sadece `enable` manuel verildikten sonra hareket eder.
- Yuz kaybinda hedef tut, uzun kayipta stop.
- Park komutu manuel test edilmeden otomatik shutdown'a baglanmaz.

## Danisma Promptu

Asagidaki promptu bir robotik/embedded/vision uzmani ya da baska bir AI
danismanina aynen verebilirsin:

```text
RobotKOL adli bir robot kol projem var. Mevcut repo mimarisi su sekilde:

- Raspberry Pi ust beyin, Teensy 4.0 gercek zamanli motor kontrolcusu.
- Pi ile Teensy USB-Serial uzerinden satir bazli JSON konusuyor.
- Teensy firmware 4 adet NEMA17 + TMC2209 stepper eksenini, 2 servo cikisini ve
  4 adet AS5600 encoder'i kontrol ediyor.
- Encoderlar PCA9548A uzerinden 1,2,4,6 kanallarinda okunuyor.
- VL53L1X ToF sensoru Teensy'de degil, Raspberry Pi I2C bus'inda.
- Mevcut komutlar: move, move_deg, servo, en, stop, home, hold, hold_axes,
  scan_i2c, diag, set_current, tmc_status.
- Telemetri 20 Hz: enc_deg, pos_steps, joint_deg, en.
- Firmware'de su an ortak donusum var: 200 step/rev, 16 microstep, 28.4:1
  gearbox, yaklasik 252.44 microstep/degree.
- Teensy watchdog 500 ms komut alamazsa stop ve disable yapiyor.
- Windows tarafinda test icin OpenCV/PC webcam, pygame/COM port; Pi tarafinda
  Raspberry Pi Camera Module 3 ve Picamera2/libcamera hedefleniyor.

Mekanik hedef:

- Kol 50x50 cm tahta platforma monte.
- Uctaki servo gripper iptal edilecek.
- Uca telefon/tablet veya kucuk monitor tasiyici/VESA benzeri bir mount
  takilacak.
- Mount uzerinde kamera ve ToF sensoru olacak.
- Amac, bilgisayar basindaki kullanicinin yuzunu izleyip ekranin konumunu
  kullanicinin belirledigi mesafe ve kadraj merkezine gore otonom ayarlamak.
- Kullanici arkaya yaslanirsa, saga/sola kayarsa veya yaklasip uzaklasirsa
  robot kol ekran pozisyonunu yumusak ve guvenli sekilde duzeltecek.
- Sistem kapanirken kol guvenli park pozuna gitmeli; ani guc kesilmesinde
  motorlar gucsuz kalinca kolun cokmemesi icin donanim/yazilim onlemleri
  tasarlanmali.

Senden istedigim:

1. Bu mimaride yuz algilama + ToF + ileri/geri kinematik + Teensy hareket
   kontrolu icin en dogru yazilim mimarisini oner.
2. Kinematik model icin hangi olculeri, frame tanimlarini, DH parametrelerini
   veya alternatif robot model parametrelerini istemem gerektigini listele.
3. 4 stepper + tablet mount icin uygun FK/IK yaklasimini anlat:
   - J1 yaw + J2/J3/J4 planar pitch varsayimi uygun mu?
   - Analitik IK yeterli mi, sayisal IK gerekir mi?
   - Tabletin kameraya/yuze bakma yonelimi nasil korunmali?
4. Kamera ve ToF verisinden hedef ekran pose'u nasil uretilmeli?
   - Face bbox/landmark, goruntu merkezi hatasi, ToF mesafesi nasil fuse edilir?
   - Deadband, low-pass/Kalman/One Euro filter, hiz ve ivme limitleri nasil
     secilir?
5. Windows PC webcam ile robotu oynatmadan algoritmayi nasil test etmeliyim?
6. Raspberry Pi Linux tarafinda Picamera2/libcamera, VL53L1X I2C ve Teensy
   serial loop nasil kurgulanmali?
7. Guvenli park icin yazilim sekansi ve ani guc kaybi icin zorunlu donanim
   onlemleri nelerdir?
8. Teensy firmware'e hangi yeni komutlar/telemetri alanlari eklenmeli, hangileri
   Pi tarafinda kalmali?
9. Test plani ver: unit test, simulator, kuru calisma, gercek robot, hata
   senaryolari, kabul kriterleri.

Lutfen cevabi once kritik riskler ve kararlar, sonra asamali yol haritasi,
sonra gerekli veri formu, sonra ornek kontrol algoritmasi/pseudocode olarak
ver. Varsayim yaptigin yerleri acikca isaretle. Kod onermeden once guvenlik ve
mekanik dusme riskini ozellikle degerlendir.
```

## Kaynak Notlari

- Raspberry Pi Camera Module 3/Picamera2 tarafinda resmi kamera yazilim akisi:
  https://www.raspberrypi.com/documentation/computers/camera_software.html
- Picamera2 manual:
  https://datasheets.raspberrypi.com/camera/picamera2-manual.pdf
- Windows ve genel webcam testleri icin OpenCV `VideoCapture`:
  https://docs.opencv.org/3.4/d8/dfe/classcv_1_1VideoCapture.html
- Yuz tespiti icin MediaPipe Face Detector Python:
  https://ai.google.dev/edge/mediapipe/solutions/vision/face_detector/python
- VL53L1X icin Adafruit CircuitPython kutuphanesi:
  https://docs.circuitpython.org/projects/vl53l1x/en/latest/
