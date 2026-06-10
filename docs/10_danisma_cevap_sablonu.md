Önce güvenlik ve mimari kararları netleştirip, ardından algılama, kinematik, protokol ve test planını birbirine bağlayacağım. Kod yerine ölçülmesi gereken mekanik veriler, güvenli sınırlar ve otonoma geçiş kriterlerine odaklanıyorum.

Motor disable/watchdog davranışını güvenli kabul etmeyip fail-safe enerji/denge tasarımını ayrı ele alacağım. Pi algı/karar, Teensy deterministik hareket/güvenlik katmanı olacak.

Thought for 8m 31s
1. Kritik riskler ve temel kararlar

En önemli karar: bu proje önce güvenlik ve mekanik taşıma problemi, sonra yüz takip problemi olarak ele alınmalı. Kamera/yüz algılama nispeten çözülebilir; asıl risk, uçta tablet/monitor taşıyan 4 eksenli step motorlu kolun insan yüzüne yakın çalışması ve enerji kesilince kontrolsüz düşmesidir.

Varsayımlarımı açıkça yazıyorum:

Kol kinematiği şu şekilde varsayılıyor: J1 dikey yaw, J2/J3/J4 aynı düzlemde çalışan pitch eksenleri.
AS5600 encoder’ların eklem çıkış açısını ölçtüğü varsayılıyor. Eğer motor tarafını ölçüyorlarsa hata/boşluk değerlendirmesi değişir.
Kamera, ToF ve ekran/tablet taşıyıcı aynı uç platform üzerinde ve yaklaşık aynı yöne bakıyor varsayılıyor.
Uç yükün ağırlığı, ağırlık merkezi ve kol link uzunlukları henüz bilinmiyor. Bu nedenle “tablet olur, küçük monitor de olur” diyemem; monitor/VESA yükü mevcut NEMA17 + redüktör mimarisi için ciddi risk olabilir.
Mevcut 200 step/rev × 16 microstep × 28.4 / 360 ≈ 252.44 microstep/degree dönüşümü matematiksel olarak doğru görünüyor, ama gerçek sistemde mikrostep, redüktör oranı, backlash ve encoder yön/offset kalibrasyonu ile doğrulanmalı.

Kritik riskler:

Mekanik çökme riski
Step motorlar güç kesilince tork kaybeder. Redüktör 28.4:1 olsa bile self-locking olduğu varsayılmamalı. Tablet/monitor ağırlığı kol uzadığında omuz ve dirsek eklemlerinde yüksek moment oluşturur.
Örnek kaba hesap: 0.7 kg tablet + taşıyıcı, ağırlık merkezi omuzdan 35 cm uzaktaysa yalnızca uç yük momenti yaklaşık
0.7 × 9.81 × 0.35 ≈ 2.4 N·m olur. Buna link ağırlıkları da eklenir. Bu değer küçük bir NEMA17 sistemi için ciddi olabilir.
İnsan yüzüne yakın çalışan robot riski
Kamera ve ToF güvenlik sensörü değildir. ToF mesafe ölçüyor diye robotun insanla güvenli çalıştığı kabul edilmemeli. Minimum yaklaşma mesafesi, hız limiti, ivme limiti, fiziksel acil stop, yumuşak kenarlar ve mekanik sınırlar şart.
Mevcut watchdog davranışı riskli
“500 ms komut gelmezse motorları durdurup disable yapıyor” davranışı, uçta yük varken tehlikeli olabilir. Haberleşme kopunca motoru disable etmek kolun düşmesine neden olabilir. Bu uygulamada watchdog’un varsayılan aksiyonu disable değil, kontrollü dur + hold + gerekirse fren olmalı.
ToF verisi her zaman yüz mesafesi değildir
VL53L1X 4 m’ye kadar ve 50 Hz’e kadar ölçüm yapabilen bir ToF sensörüdür; ayrıca tipik 27° FoV ve programlanabilir ROI özellikleri vardır. Ancak sensör ışını yüz yerine duvarı, monitörü, omzu veya arka planı görebilir. Bu yüzden ToF verisi yüz algısıyla kapılanmalı, tek başına robot hareket ettirmemeli.
ROS2 ilk aşamada şart değil
Bu sistemde gerçek zamanlı step üretimi Teensy’de kalacağı için Raspberry Pi tarafında ilk aşama saf Python mimarisi daha güvenli ve hızlı geliştirilir. ROS2; rosbag, RViz, TF, MoveIt ve modüler node mimarisi gerektiğinde ikinci aşama için mantıklı. ROS2’de executor’lar callback’leri işletir, ama gerçek zamanlı davranış için hâlâ jitter, bloklama, bellek ayırma gibi konular özel olarak yönetilmelidir.

Temel karar önerim:

Pi: Algılama, karar, kinematik, güvenlik üst katmanı, loglama.
Teensy: Gerçek zamanlı step üretimi, sürücü/encoder okuma, eklem limitleri, hareket profili, watchdog, fault yönetimi.
İlk sürüm: Saf Python + Teensy JSON serial.
ROS2: İlk çalışan sistemden sonra, özellikle simülasyon/URDF/RViz/rosbag/MoveIt ihtiyacı doğarsa.
2. Önerilen sistem mimarisi
Raspberry Pi tarafı

Pi üzerinde şu modüller çalışmalı:

RobotKOL Pi App
│
├─ CameraProvider
│   ├─ WindowsWebcamProvider  -> OpenCV VideoCapture
│   └─ PiCameraProvider       -> Picamera2 / libcamera
│
├─ FaceDetector
│   └─ MediaPipe / alternatif OpenCV DNN
│
├─ ToFReader
│   └─ VL53L1X I2C okuma + geçerlilik filtresi
│
├─ PerceptionFusion
│   ├─ yüz merkezi
│   ├─ yüz boyutu
│   ├─ güven skoru
│   ├─ ToF mesafesi
│   └─ fused face state
│
├─ BehaviorStateMachine
│   ├─ IDLE
│   ├─ ACQUIRE_FACE
│   ├─ TRACKING
│   ├─ LOST_HOLD
│   ├─ PARKING
│   ├─ PARKED
│   ├─ FAULT
│   └─ ESTOP
│
├─ VisualServoController
│   └─ yüz hatasından hedef uç pozisyon/yönelim düzeltmesi
│
├─ Kinematics
│   ├─ FK
│   ├─ IK
│   ├─ joint limits
│   ├─ workspace limits
│   └─ collision / keep-out checks
│
├─ SerialRobotClient
│   └─ Teensy JSON line protocol
│
├─ SafetySupervisor
│   ├─ hız/ivme limitleri
│   ├─ minimum mesafe
│   ├─ face loss
│   ├─ ToF invalid
│   ├─ comm timeout
│   └─ park/shutdown policy
│
└─ Logger / Replay / Config
    ├─ JSONL veya CSV log
    ├─ video opsiyonel
    └─ YAML config

Raspberry Pi Camera Module 3 için Pi tarafında Picamera2 kullanmak mantıklı; Raspberry Pi dokümantasyonu Picamera2’yi libcamera/rpicam tabanlı, Python için kolay kullanılan API olarak tanımlıyor. Camera Module 3 ise 12 MP Sony IMX708 tabanlı ve powered autofocus destekli.

Autofocus konusunda dikkat: yüz algılama sırasında sürekli focus hunting olursa bbox ve yüz boyutu zıplayabilir. İlk testlerde ya sabit/manuel focus ya da kontrollü continuous autofocus kullanılmalı; kamera intrinsics kalibrasyonu da gerçek çalışma mesafesinde yapılmalı.

Teensy tarafı

Teensy’de kalması gerekenler:

Step pulse üretimi.
TMC2209 STEP/DIR, UART ayarları ve diagnostikleri.
Eklem bazlı trapez/S-curve hız profili.
Encoder okuma.
Joint angle hesaplama.
Encoder-step tutarlılık kontrolü.
Homing.
Soft limit ve mümkünse hard limit takibi.
soft_stop, estop, park, hold gibi güvenlik durumları.
Watchdog.
Motor current/hold current yönetimi.
Fault latch.

TMC2209’un STEP/DIR arayüzü, UART konfigürasyonu, diagnostik özellikleri ve 2A RMS sınıfında sürüş kabiliyeti var; bunlar low-level motion ve sürücü durumu takibi için kullanılmalı. Ancak TMC2209 diagnostikleri güvenlik sertifikalı çarpışma algılama gibi düşünülmemeli.

Windows test modu ile Raspberry Pi gerçek modu ayrımı

Algoritma çekirdeği aynı kalmalı, sadece donanım arayüzleri değişmeli.

Ortak algoritma:
- FaceDetector
- PerceptionFusion
- VisualServoController
- Kinematics
- SafetySupervisor
- Logger

Windows modu:
- CameraProvider = OpenCV webcam
- DistanceProvider = mock / face-size estimate / slider
- RobotInterface = SimRobot veya LogOnlyRobot

Raspberry Pi modu:
- CameraProvider = Picamera2
- DistanceProvider = VL53L1X I2C
- RobotInterface = TeensySerialRobot

Bunu config ile seç:

mode: windows_webcam_test
camera:
  type: opencv
  index: 0
distance:
  type: mock_from_face_size
robot:
  type: simulation
mode: raspberry_pi_robot
camera:
  type: picamera2
distance:
  type: vl53l1x
robot:
  type: teensy_serial
  port: /dev/ttyACM0

Bu sayede Windows’ta robot yokken yüz takip algoritması, filtreleme, deadband, loglama ve karar makinesi denenebilir. Pi’ye geçince algoritma değişmez, sadece input/output sürücüleri değişir.

ROS2 gerekli mi?

İlk aşamada hayır.

Saf Python daha mantıklı çünkü:

Tek Pi, tek Teensy, tek kamera, tek ToF var.
Düşük seviye gerçek zamanlı iş Teensy’de.
Geliştirme hızlı olur.
Debug ve log daha kolaydır.
JSON serial protokol zaten mevcut.

ROS2’ye geçmek şu durumlarda mantıklı olur:

URDF/RViz ile görselleştirme istiyorsan.
rosbag benzeri kayıt/replay istiyorsan.
MoveIt veya sayısal IK/planlama eklemek istiyorsan.
Birden fazla node, sensör, UI, network client kullanacaksan.
İleride sistemi başkalarıyla modüler paylaşmak istiyorsan.

Önerim: çekirdek kütüphaneyi ROS2’den bağımsız yaz, daha sonra gerekirse ROS2 node wrapper ekle.

3. Algoritma akışı
3.1 Yüz algılama çıktıları

İlk algoritma için MediaPipe Face Detector uygun bir aday. MediaPipe Face Detector, canlı video dahil görüntülerde yüz konumu, bounding box ve 6 yüz landmark’ı verir; ayrıca confidence threshold ayarı destekler.

Her frame için şu veri yapısını üret:

FaceObservation:
- timestamp
- valid: true/false
- bbox: x, y, w, h
- center_px: cx, cy
- landmarks:
  - left_eye
  - right_eye
  - nose_tip
  - mouth
  - left_ear_tragion
  - right_ear_tragion
- score
- face_area
- face_height

Yüz merkezi için sadece bbox merkezi kullanma. Daha sağlam merkez:

face_center = weighted_average(
  bbox_center,
  eye_midpoint,
  nose_tip
)

Başlangıçta pratik yaklaşım:

cx = bbox_x + bbox_w / 2
cy = bbox_y + bbox_h / 2
face_size = bbox_h veya sqrt(bbox_area)
score = detector confidence

Birden fazla yüz varsa:

Önceki takip edilen yüze en yakın olanı seç.
Yoksa en büyük ve en güvenilir yüzü seç.
İki yüz arasında kararsızlık varsa hareketi durdur.
Tracking sırasında yüz değiştirme histerezisi kullan.
3.2 Görüntü hatası

Hedef kadraj merkezi kullanıcı tarafından belirlenmeli:

target_cx = image_width  * user_target_x
target_cy = image_height * user_target_y

Örnek:

user_target_x = 0.50
user_target_y = 0.42

Yani yüz tam ortadan biraz yukarıda tutulabilir.

Normalize hata:

err_u = (cx - target_cx) / image_width
err_v = (cy - target_cy) / image_height

Kamera intrinsics biliniyorsa daha iyi form:

theta_x = atan((cx - target_cx) / fx)
theta_y = atan((cy - target_cy) / fy)

Burada theta_x ve theta_y, yüzün kamera eksenine göre açısal hatasıdır.

3.3 ToF ile yüz verisinin birleştirilmesi

ToF ölçümünü doğrudan “yüz mesafesi” sayma. Şu koşullarda ToF güvenilir kabul edilmeli:

Face valid.
Face score yeterli.
Yüz bbox’u ToF optik ekseninin görüntüdeki izdüşümüne yakın.
ToF mesafesi geçerli aralıkta.
Ani sıçrama yok.
ToF okuması son birkaç frame içinde tutarlı.
Eğer VL53L1X ROI ayarı kullanılacaksa, ROI yüz bölgesine veya ekran merkez hattına göre daraltılmış.

Füzyon önerisi:

d_tof = VL53L1X ölçümü
d_vis = k / face_height      # kalibrasyonla elde edilen kaba görsel mesafe

Başlangıçta:

if tof_valid and face_near_center:
    d_fused = 0.8 * d_tof + 0.2 * d_vis
elif tof_valid:
    d_fused = 0.5 * d_tof + 0.5 * d_vis
elif face_valid:
    d_fused = d_vis, ama düşük güvenle
else:
    distance invalid

Daha sonra küçük bir Kalman filtresi veya alpha-beta filtresi eklenebilir.

Önerilen filtreleme:

ToF için 3 veya 5 örnek median filtre.
Yüz merkezi için exponential moving average.
Yüz boyutu için daha ağır filtre.
Ani sıçrama reddi: örneğin |d_now - d_prev| > 150 mm/frame ise geçici reject.
Frame timestamp kontrolü: eski veriyle hareket üretme.
3.4 Hedef mesafe ve kadraj merkezine göre hareket

Bu uygulamada doğrudan “pixel error → motor step” yapılmamalı. Daha güvenli yaklaşım:

Kamera görüntüsünden açısal hata hesapla.
ToF/görsel füzyondan mesafe hesapla.
Kamera frame’inde küçük bir hedef düzeltme üret.
Bu düzeltmeyi base frame’e dönüştür.
IK ile eklem hedeflerine çevir.
Teensy’ye küçük, limitli joint target gönder.

Kamera frame’inde yaklaşık düzeltme:

e_x = d_fused * tan(theta_x)
e_y = d_fused * tan(theta_y)
e_z = d_fused - d_target

Yorum:

e_x: kullanıcının sağ/sol kadraj hatası.
e_y: yukarı/aşağı kadraj hatası.
e_z: kullanıcı hedef mesafeden uzak mı yakın mı?

Sonra:

delta_cam = [
  Kx * e_x,
  Ky * e_y,
  Kz * e_z
]

Bu delta_cam mutlaka sınırlandırılmalı:

max_delta_per_cycle: 2-5 mm başlangıç
max_cart_speed:      10-30 mm/s başlangıç
max_cart_accel:      düşük
max_joint_speed:     3-10 deg/s başlangıç

İlk gerçek robot testlerinde daha da düşük değerler kullan:

max_cart_speed: 5-10 mm/s
max_joint_speed: 2-5 deg/s
3.5 Deadband ve histerezis

Robot yüzün mikro hareketlerini takip etmemeli. Kullanıcı hafifçe kıpırdadığında kol titrememeli.

Başlangıç değerleri:

horizontal_deadband: ±0.03 image width
vertical_deadband:   ±0.03 image height
distance_deadband:   ±30-50 mm
min_tracking_score:  0.6 veya üzeri
stable_face_frames:  5 frame
move_enable_delay:   200-500 ms kalıcı hata

Histerezis:

hareket başlatma eşiği > hareket durdurma eşiği

Örnek:

start_horizontal_move if |err_u| > 0.05
stop_horizontal_move  if |err_u| < 0.025
3.6 Kararsızlık ve salınım önleme

Şunları özellikle ekle:

Tek yüz seçimi ve yüz değiştirme kilidi.
Yüz kaybolunca son tespit edilen lokasyona agresif hareket etme.
Mesafe verisi invalid ise ileri/geri hareketi durdur.
Yalnızca açısal merkezleme güvenliyse yaw/pitch düzeltmesi yap.
Görsel servo kazançlarını düşük tut.
Hareket komutlarını küçük parçalara böl.
Her hedef IK sonrası limit/collision check’ten geçsin.
Encoder following error artarsa autonomy kapansın.
3.7 Yüz kaybı durumları

Önerilen davranış:

0 - 300 ms yüz yok:
    Son geçerli durumu filtreyle tahmin et, yeni agresif hareket yok.

300 ms - 1.5 s yüz yok:
    soft_stop + hold.

1.5 s - 5 s yüz yok:
    LOST_HOLD durumunda kal.
    Motorlar disable edilmez.
    Ekran kullanıcıya doğru ilerlemez.

> 5 s yüz yok:
    Varsayılan: hold.
    Opsiyonel: sadece ortam güvenli ve ToF/engel kontrolü uygunsa yavaş park.

Benim önerim: yüz kaybında otomatik park varsayılan olmasın. Çünkü yüz kaybı, kullanıcının elini kameranın önüne koyması veya kameranın karanlıkta kalması gibi durumlarda da olur. Park hareketi sırasında insanın nerede olduğu bilinmiyor olabilir.

4. Kinematik yaklaşım
4.1 J1 yaw + J2/J3/J4 planar pitch varsayımı uygun mu?

Evet, eğer mekanik gerçekten şu yapıdaysa uygundur:

J1: base yaw, dikey eksen
J2: shoulder pitch
J3: elbow pitch
J4: wrist pitch

Bu yapı 4 DOF verir:

3D uç pozisyonu: yaklaşık kontrol edilebilir.
Ekran/kamera pitch yönelimi: kontrol edilebilir.
Ekranın kullanıcıya yaw ile dönmesi: J1 ile kontrol edilebilir.
Roll bağımsız kontrol edilemez.
Yaw, pozisyon ve yönelim arasında kısıtlıdır; yani tam 6D pose kontrolü yoktur.

Bu robot için hedef “tam endüstriyel 6D pose” değil, ekranı kullanıcının yüzüne doğru konumlandırmak olduğu için 4 DOF yeterli olabilir. Ama ekranın her zaman tam düz, roll’süz ve yüz normaline ideal bakması gerekiyorsa mekanik kısıtlar netleşmeli.

4.2 Analitik IK yeterli mi?

İlk aşamada analitik IK yeterli ve tercih edilir.

Yaklaşım:

Hedef uç pozisyonu:
p_target = [x, y, z]
Base yaw:
J1 = atan2(y, x)
Planar düzleme indir:
r = sqrt(x^2 + y^2)
z = z
Tool/screen/camera offset’ini çıkararak wrist center hesapla.
J2/J3 için 2-link planar IK:
cos(J3) = (r_w^2 + z_w^2 - L2^2 - L3^2) / (2 L2 L3)
J3 = acos(cos(J3))  # elbow-up veya elbow-down seçimi

J2 = atan2(z_w, r_w) - atan2(L3 sin(J3), L2 + L3 cos(J3))
J4 ile istenen uç pitch korunur:
J4 = pitch_target - J2 - J3 + offset

Burada işaretler ve offset’ler senin mekanik tanımına göre netleşir.

4.3 Sayısal IK ne zaman gerekir?

Şu durumlarda sayısal IK veya optimizasyon mantıklı olur:

Link eksenleri ideal paralel değilse.
Kamera/tablet offset’i karmaşıksa.
Tablet büyük olduğu için çarpışma geometrisi önemliyse.
Joint limitler dar ve analitik çözüm sık sık sınırda kalıyorsa.
Birden fazla hedef aynı anda optimize edilecekse:
yüz merkezleme
mesafe
ekran pitch
joint limitten uzak durma
platform sınırı
self-collision önleme

Ama ilk sürümde sayısal IK’yi ana kontrolcü yapma. Önce analitik IK + limit check + branch seçimi kullan. Daha sonra sayısal IK’yi “iyileştirici” olarak ekleyebilirsin.

4.4 Tablet/kamera kullanıcının yüzüne nasıl bakmalı?

İki farklı hedef var; bunları karıştırmamak gerekir:

Kamera yüzü kadrajda tutmalı.
Ekran/tablet kullanıcıya ergonomik açıyla bakmalı.

Kamera ekran merkezinden offsetliyse, kamerada yüzü tam merkeze almak ekranı ideal hizalamayabilir. Bu nedenle şu dönüşümler ölçülmeli:

T_screen_camera
T_screen_tof
T_j4_screen

Önerilen kontrol:

Görsel servo ile yüzü kamera hedef noktasında tut.
Ekran normalini yüz doğrultusuna yaklaşık hizala.
Kullanıcı tarafından ayarlanabilir offset ver:
ekran biraz aşağı/yukarı baksın
yüz kadrajda biraz yukarıda kalsın
ideal mesafe ekran düzleminden hesaplansın, ToF sensör merkezinden değil
4.5 Platform ve çarpışma limitleri

50×50 cm platform için yazılımda şu sanal sınırlar olmalı:

platform_x_min, platform_x_max
platform_y_min, platform_y_max
z_min_table_clearance
z_max
human_min_distance
screen_min_distance
base_keepout
self_collision_zones

Her IK çözümü şu testlerden geçmeli:

1. Joint limit içinde mi?
2. Joint hız/ivme limitini aşar mı?
3. Uç nokta platform sınırından çıkar mı?
4. Tablet/monitor platforma çarpar mı?
5. Linkler birbirine çarpar mı?
6. Ekran kullanıcıya minimum mesafeden fazla yaklaşır mı?
7. Çözüm singular veya limit dibinde mi?
8. Önceki pozisyondan geçiş güvenli mi?

Önemli: Sadece hedef pozisyonu değil, hareket yolu da güvenli olmalı. Özellikle park hareketinde ara pozisyonlar tanımlanmalı.

5. Kinematik veri formu

Aşağıdaki bilgiler olmadan güvenilir IK, park ve çarpışma planı yapılamaz.

5.1 Koordinat sistemi
Base frame adı:
Platform frame adı:

Platform boyutu:
- X yönü:
- Y yönü:
- Z yönü:

Base konumu:
- platform merkezine göre x:
- platform merkezine göre y:
- base yüksekliği z:

Pozitif yönler:
- +X:
- +Y:
- +Z:

Önerilen konvansiyon:

+X: kullanıcının olduğu yöne doğru
+Y: kullanıcının soluna doğru
+Z: yukarı

Ama bunu mekanik kurulumla sabitlemek gerekir.

5.2 Link uzunlukları
L1/base height:
L2/shoulder-to-elbow:
L3/elbow-to-wrist:
L4/wrist-to-tool flange:
screen center offset:
camera offset:
tof offset:

Her biri için:

değer:
birim:
ölçüm noktası:
not:
5.3 Eklem tanımları

Her eklem için:

Joint name:
- J1 yaw
- J2 shoulder pitch
- J3 elbow pitch
- J4 wrist pitch

Axis direction:
Positive rotation direction:
Zero angle physical pose:
Encoder reading at zero:
Step position at zero:
Gear ratio:
Microstep:
Steps per degree:
Soft min angle:
Soft max angle:
Hard min angle:
Hard max angle:
Homing method:
Home speed:
Home direction:
5.4 Encoder kalibrasyonu

Her AS5600 için:

encoder_i:
- mux_channel:
- raw_zero:
- raw_min:
- raw_max:
- sign:
- joint_deg = sign * raw_deg + offset
- wrap behavior:
- magnet status valid range:

Özellikle AS5600 0-360° wrap verdiği için eklem hareket aralığı wrap bölgesinden geçiyorsa yazılımda unwrap mantığı gerekir.

5.5 Kamera / ToF / ekran mount offsetleri
T_j4_screen:
- x, y, z
- roll, pitch, yaw

T_screen_camera:
- x, y, z
- roll, pitch, yaw

T_screen_tof:
- x, y, z
- roll, pitch, yaw

Camera intrinsics:
- fx
- fy
- cx
- cy
- distortion coeffs

ToF:
- optical axis direction
- FoV
- ROI config
- mounting tilt
5.6 Yük bilgisi
tablet/monitor mass:
mount mass:
total payload mass:
payload center of gravity:
screen dimensions:
VESA/mount dimensions:
cable drag:
max expected torque at J2:
max expected torque at J3:

Kablo sürtünmesi ve kablo çekmesi de hesaba katılmalı; kamera ve ToF kabloları hareketi bozabilir.

5.7 Park pozisyonu
Park pose:
- J1:
- J2:
- J3:
- J4:

Park öncesi ara pozisyon 1:
Park öncesi ara pozisyon 2:

Parkta:
- kol mekanik desteğe oturuyor mu?
- motorlar disable edilebilir mi?
- fren devrede mi?
- ekran platforma temas ediyor mu?
- ekran yüzeyi korunuyor mu?
6. Güvenli park ve güç kesilmesi planı
6.1 Normal yazılım kapatmada sıra

Önerilen shutdown sırası:

1. Otonom takip kapatılır.
2. Yeni yüz takip hareketleri engellenir.
3. Mevcut hareket soft_stop ile yavaşlatılır.
4. Sistem PARKING moduna geçer.
5. Eğer uç kullanıcıya yakınsa önce yavaşça geri/üst güvenli ara poza çekilir.
6. Tanımlı park ara pozisyonları izlenir.
7. Kol mekanik destekli park pozisyonuna indirilir.
8. Encoder ve step pozisyonu kontrol edilir.
9. parked=true alınır.
10. Motor hold current azaltılır.
11. Eğer park pozisyonu mekanik olarak güvenliyse motor disable edilir.
12. Pi kapanır.

Park pozisyonu şu özellikleri taşımalı:

Kolun ağırlık merkezi tabana yakın olmalı.
Uç yük platform/destek üzerinde taşınmalı.
Eklem torkları minimum olmalı.
Enerji kesilse bile kol düşmemeli.
Tablet/monitor yüzeyi zarar görmemeli.
Kablo gerilimi olmamalı.
6.2 Ani güç kesilmesinde yazılım yeterli mi?

Hayır. Yazılım tek başına yeterli değildir.

Ani güç kesilirse:

Pi kapanır.
Teensy kapanır.
TMC2209 sürücüler kapanır.
Step motor hold torque kaybolur.
Kol ağırlık altında düşebilir.

Bu nedenle en az bir donanım önlemi gerekir. Uçta tablet/monitor varsa tercihen birkaç önlem birlikte kullanılmalı.

6.3 Donanım önlemleri

Öncelik sırasıyla önerim:

A) Mekanik fail-safe

En güvenilir katman budur.

Omuz ve dirsek için counterbalance yay/gazlı amortisör.
Park pozisyonunda fiziksel cradle/destek.
Mekanik hard stop.
Uç yük için güvenlik tether.
Ağır monitor için taşıyıcıyı kola değil, ayrı destekli mekanizmaya bağlama.
B) Normalde kilitli fren

Özellikle J2 ve J3 için:

spring-applied, power-released brake

Yani enerji yokken fren kapalıdır. Enerji verince fren açılır. Bu, güç kesilmesinde doğru davranıştır.

C) UPS / yedek enerji

UPS iki amaçla kullanılabilir:

Pi/Teensy’nin kontrollü kapanması.
Motorların park pozisyonuna gidecek kadar kısa süre enerjili kalması.

Ama motorları park ettirecek UPS, sadece Pi UPS’inden çok daha güçlü olmalıdır. Motor beslemesi için ayrı kapasite hesabı gerekir.

D) Low-voltage detection

Motor beslemesi düşmeye başladığında Teensy bunu erken görmeli:

vin_motor < threshold:
    autonomy off
    soft_stop
    park veya brake engage
    fault latch

Mantık beslemesini birkaç yüz milisaniye veya birkaç saniye ayakta tutmak için küçük UPS/supercap faydalı olabilir. Ama supercap ile tüm kolu park ettirme çoğu durumda gerçekçi olmayabilir; daha çok fren tetikleme ve state kaydı için uygundur.

E) Self-locking redüktör

Worm gear gibi self-locking redüktörler düşme riskini azaltabilir. Ancak mevcut 28.4:1 gearbox’ın self-locking olduğu varsayılmamalı. Test edilmeli:

motor enerjisiz
maksimum yük bağlı
kol en kötü açıda
kontrollü güvenlik ortamında
düşme / geri sürülme var mı?
F) Yazılımsal hold current

Bu sadece enerji varken işe yarar. Güç kesilince koruma sağlamaz. Ayrıca yüksek hold current motor ve sürücüyü ısıtır.

6.4 Mevcut watchdog riskli mi?

Evet, bu uygulama için mevcut davranış riskli.

Şu an:

500 ms komut yok -> stop + disable

Önerilen:

500 ms komut yok -> controlled stop + hold

Daha doğru watchdog davranışı:

if cmd_age_ms > watchdog_ms:
    state = COMMS_TIMEOUT
    stop trajectory generation
    decelerate with safe ramp
    hold motors enabled
    do not accept auto motion
    report fault/warning

Motor disable sadece şu durumlarda yapılmalı:

Kol parkta ve mekanik olarak destekli.
Frenler devrede.
Kullanıcı manuel olarak disable istedi.
Aşırı sıcaklık/elektriksel fault nedeniyle kaçınılmaz.
Gerçek fiziksel E-stop güvenli frenle birlikte devrede.

Önemli ayrım:

soft_stop:
    kontrollü dur, motorları tut

estop:
    acil duruş, fren devreye girer, gerekirse güç kesilir

Fren yoksa “estop = disable” tehlikeli olabilir. Bu durumda acil stop devresi mekanik çökme riskini çözecek şekilde tasarlanmalıdır.

7. Teensy / Pi protokol önerisi

Mevcut komutlar faydalı ama bu uygulama için durum makinesi ve güvenlik alanları eklenmeli.

7.1 Komutlar
heartbeat

Pi’nin canlı olduğunu bildirir.

{"cmd":"heartbeat","seq":1001,"mode":"auto","t_ms":123456}
get_state

Anlık state ister.

{"cmd":"get_state","seq":1002}
target_joint

Pi IK çözdükten sonra Teensy’ye eklem hedefi verir.

{
  "cmd":"target_joint",
  "seq":1003,
  "q_deg":[0.0,25.0,-40.0,15.0],
  "v_deg_s":[5,5,5,5],
  "a_deg_s2":[20,20,20,20],
  "profile":"s_curve",
  "hold":true
}

İlk sürümde Pi’nin Cartesian target değil, joint target göndermesini öneririm. Böylece IK, collision ve workspace kontrolü Pi tarafında kalır; Teensy deterministik hareket yapar.

soft_stop

Kontrollü duruş.

{"cmd":"soft_stop","seq":1004,"reason":"face_lost","hold":true}
estop

Acil duruş isteği.

{"cmd":"estop","seq":1005,"reason":"user_button"}

Not: Seri porttan gelen estop gerçek güvenlik E-stop’un yerine geçmez. Fiziksel E-stop, motor gücü/fren hattına donanımsal bağlı olmalı.

park

Teensy’de kayıtlı güvenli park sekansı çalıştırır.

{"cmd":"park","seq":1006,"profile":"normal","hold_after":false}

Profil seçenekleri:

normal
slow
fast_safe

fast_safe bile çarpma riski yaratmayacak sınırlarla çalışmalı.

set_safety

Watchdog ve limitleri ayarlar.

{
  "cmd":"set_safety",
  "seq":1007,
  "watchdog_ms":500,
  "timeout_action":"soft_stop_hold",
  "following_error_deg":[2.0,2.0,2.0,2.0],
  "joint_min_deg":[-90,-20,-120,-90],
  "joint_max_deg":[90,90,60,90]
}
brake

Fren varsa:

{"cmd":"brake","seq":1008,"action":"engage"}
{"cmd":"brake","seq":1009,"action":"release"}

Fren release ancak motorlar hazır ve hold torque aktifse yapılmalı.

clear_fault

Fault temizleme.

{"cmd":"clear_fault","seq":1010}

E-stop temizleme seri komutla otomatik olmamalı. Fiziksel reset veya özel prosedür gerektirmeli.

7.2 Telemetri alanları

Teensy düzenli olarak şu alanları göndermeli:

{
  "type":"state",
  "schema":1,
  "t_ms":123456,
  "seq_ack":1003,

  "state":"MOVING",
  "mode":"AUTO",

  "moving":true,
  "homed":true,
  "parked":false,
  "enabled":true,
  "hold":true,

  "cmd_age_ms":42,
  "watchdog_ms":500,

  "q_cmd_deg":[0.0,25.0,-40.0,15.0],
  "q_step_deg":[0.0,24.8,-39.9,15.1],
  "q_enc_deg":[0.1,24.7,-40.2,15.0],
  "q_err_deg":[0.1,-0.1,-0.3,-0.1],

  "pos_steps":[0,6311,-10098,3787],

  "encoder_valid":[true,true,true,true],
  "encoder_error":[false,false,false,false],
  "following_error":[false,false,false,false],

  "driver_ok":[true,true,true,true],
  "driver_fault":[false,false,false,false],

  "motor_voltage":24.0,
  "undervoltage":false,

  "brake_state":["none","released","released","none"],

  "fault":false,
  "fault_code":"NONE",
  "fault_detail":""
}

Gerekli state’ler:

BOOT
DISABLED
HOMING
READY
MOVING
HOLDING
PARKING
PARKED
SOFT_STOPPED
COMMS_TIMEOUT
FAULT
ESTOP

Özellikle şu alanlar önemli:

moving
parked
fault
cmd_age_ms
encoder_valid
encoder_error
following_error
driver_fault
undervoltage
brake_state
homed
enabled
hold
7.3 Encoder-step tutarlılığı

Her eklem için:

q_step_deg = step sayısından hesaplanan açı
q_enc_deg  = AS5600 ölçümünden hesaplanan açı
q_err_deg  = q_enc_deg - q_step_deg

Eğer:

abs(q_err_deg) > threshold

ise:

soft_stop
fault latch
autonomy disable

Bu özellikle step kaçırma, redüktör boşluğu, encoder arızası veya mekanik sıkışma için önemlidir.

7.4 Komut güvenliği

Teensy gelen her komutu kontrol etmeli:

- JSON geçerli mi?
- schema doğru mu?
- seq monoton mu?
- q_deg array uzunluğu doğru mu?
- joint limit içinde mi?
- hız/ivme limit içinde mi?
- homed değilken hareket izni var mı?
- fault varken hareket izni var mı?
- estop varken hareket izni var mı?

Pi güvenlik kontrolü yapıyor diye Teensy kontrolü bırakmamalı.

8. Aşamalı test planı
Aşama 0 — Mekanik güvenlik incelemesi

Robot hareket ettirilmeden önce:

- Link uzunlukları ölçüldü mü?
- Uç yük ağırlığı ölçüldü mü?
- Ağırlık merkezi ölçüldü mü?
- En kötü durumda J2/J3 momentleri hesaplandı mı?
- Enerjisiz geri sürülme testi yapıldı mı?
- Park pozisyonu mekanik destekli mi?
- E-stop fiziksel olarak var mı?
- Kol düşerse ekran/insan nereye gider?

Kabul kriteri:

Enerji kesilince kol kontrolsüz düşmüyor
veya düşmeyi engelleyen fren/counterbalance/destek var.

Bu sağlanmadan insan yanında otonom test yapılmamalı.

Aşama 1 — Windows webcam ile robotsuz algoritma testi

Amaç: kamera + yüz algılama + filtre + deadband + log.

Testler:

- Tek yüz algılama
- Yüz merkezi
- Yüz boyutu
- Confidence
- Multiple face davranışı
- Yüz kaybı
- Ani ışık değişimi
- Kullanıcının sağ/sol/ileri/geri hareketi

Robot yerine simülasyon çıkışı:

desired_delta_x
desired_delta_y
desired_delta_z
desired_joint_target_mock
state

Kabul kriterleri:

- Yüz yokken hareket komutu üretilmiyor.
- Birden fazla yüzde kararsız hedef değişimi yok.
- Küçük yüz hareketlerinde komut oluşmuyor.
- Log replay ile aynı sonuç tekrar üretilebiliyor.
Aşama 2 — Simülasyon ve loglama

Basit Python FK/IK görselleştirici kur.

Input:
- q_deg
- target face error
- target distance

Output:
- robot çizimi
- platform sınırları
- tablet bounding box
- joint limit ihlali
- workspace ihlali

Kabul kriterleri:

- IK çözümü FK ile doğrulanıyor.
- Joint limit ihlalinde hedef reddediliyor.
- Platform dışı hedef reddediliyor.
- Park sekansı simülasyonda güvenli.
Aşama 3 — FK/IK doğrulama

Gerçek robotta önce yük olmadan:

- Her eklem tek tek küçük açı hareketi
- Pozitif yön doğrulama
- Encoder yön doğrulama
- Zero offset doğrulama
- FK ile fiziksel ölçüm karşılaştırması

Kabul kriterleri:

- Her eklem yönü doğru.
- Encoder-step farkı beklenen sınırda.
- FK uç pozisyon hatası kabul edilebilir.
- IK hedefleri tahmin edilen fiziksel pozisyona gidiyor.

Başlangıç kabul değeri:

joint angle error: < 1-2 derece
uç pozisyon hatası: < 10-20 mm

İlk mekanik prototip için bu değerler makul başlangıçtır; daha sonra sıkılaştırılabilir.

Aşama 4 — Teensy kuru çalışma

Robot yük taşımadan:

- target_joint
- soft_stop
- park
- estop
- watchdog
- cmd_age_ms
- encoder_error
- following_error
- driver_fault
- undervoltage simülasyonu

Kabul kriterleri:

- Haberleşme kopunca disable değil hold yapıyor.
- soft_stop rampalı duruyor.
- estop fault latch oluşturuyor.
- park sekansı doğru state değiştiriyor.
- Encoder hatası fault üretiyor.
Aşama 5 — Raspberry Pi kamera + ToF entegrasyonu

Pi üzerinde:

- Picamera2 frame timestamp
- FaceDetector timestamp
- VL53L1X timestamp
- ToF geçerlilik filtresi
- Face-ToF füzyonu
- Kamera/ToF offset kalibrasyonu

Kabul kriterleri:

- ToF invalid iken ileri/geri hareket komutu oluşmuyor.
- Yüz bbox ToF ekseni dışında iken ToF ağırlığı düşüyor.
- Mesafe filtresi ani zıplamaları reddediyor.
- Loglarda face ve ToF zamanları takip ediliyor.
Aşama 6 — Gerçek robot düşük hız testi

Önce tablet/monitor yok. Sonra dummy yük.

Sıra:

1. Motorsuz/sadece encoder gözlem.
2. Motorlar aktif, düşük hız.
3. Tek eklem hareketleri.
4. Küçük IK hareketleri.
5. Park testi.
6. Haberleşme kopma testi.
7. Yüz kaybı testi.
8. Dummy payload testi.

Kabul kriterleri:

- Maksimum hız sınırı aşılmıyor.
- Joint limit aşılmıyor.
- Encoder following error fault çalışıyor.
- Park her denemede güvenli tamamlanıyor.
- Dummy yükle enerji kesilmesi güvenli şekilde yönetiliyor.
Aşama 7 — Yarı otonom test

Otonomi tam açılmadan:

- Sadece yaw merkezleme.
- Sonra yaw + pitch.
- Sonra mesafe kontrolü.
- Sonra tam 3D küçük hareket.

Her eksen ayrı ayrı açılmalı. İleri/geri mesafe kontrolü en son açılmalı çünkü kullanıcıya yaklaşma riski en yüksek olan davranış odur.

Kabul kriterleri:

- Robot kullanıcıya minimum mesafeden fazla yaklaşmıyor.
- Yüz kaybında 0.5 s içinde hareket komutu sıfırlanıyor.
- Multiple face durumunda sistem freeze/hold yapıyor.
- Salınım yok.
Aşama 8 — Tam otonom test

Tam test ancak şu koşullarda yapılmalı:

- Mekanik düşme riski çözülmüş.
- Fiziksel E-stop hazır.
- Hız/ivme limitleri düşük.
- Minimum mesafe limiti aktif.
- Park güvenilir.
- Watchdog disable yerine hold yapıyor.
- Dummy yük testleri geçmiş.

Başlangıç kabul kriterleri:

Face center error:
    ±5% image width/height içinde settle

Distance error:
    ±30-50 mm içinde settle

Settling time:
    3-5 s içinde, agresif overshoot olmadan

Face lost:
    <= 0.5 s içinde soft_stop/hold

Comms timeout:
    watchdog süresi sonunda soft_stop_hold

Encoder following error:
    threshold aşılırsa autonomy kapanır ve fault oluşur

Shutdown:
    park tamamlanır, parked=true raporlanır

Power fail:
    kol kontrolsüz düşmez; fren/counterbalance/park desteği doğrulanmıştır

Son tasarım kararını şöyle özetlerim: RobotKOL için ilk doğru mimari ROS2’siz, Pi üzerinde modüler Python algılama/IK/güvenlik katmanı ve Teensy üzerinde deterministik joint motion/güvenlik katmanı olmalı. Ama bu sistemin başarısını asıl belirleyecek şey yüz algılama değil; uç yük moment hesabı, fren/counterbalance/park desteği, watchdog’un disable davranışının değiştirilmesi ve insan-yakını hız/mesafe limitlerinin katı uygulanması olacak.