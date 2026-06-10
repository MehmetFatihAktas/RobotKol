# 16 - Literatur Arastirmasi

## Kapsam

Bu literatur arastirmasi, RobotKOL projesinin guncel kapsamına gore
hazirlanmistir. Aktif sistem; telefon IP kameradan gelen goruntuyu PC
uzerinde isleyen, yuz merkezini ve yuzun goruntude kapladigi orani takip
eden, Teensy 4.0 uzerinden NEMA17 step motorlu robot kolu kontrol eden
otonom ekran/telefon konumlandirma prototipidir.

Bu nedenle bu literatur bolumunde Raspberry Pi, ROS2, ToF uzaklik sensoru ve
local LLM aktif sistem bileseni olarak ele alinmamistir. Uzaklik bilgisi,
gercek metrik mesafe sensoruyle degil, yuz kutusunun goruntude kapladigi
oranla goreli olarak yorumlanmaktadir.

## 1. Bilgisayar Ekrani Ergonomisi ve Problemin Konumu

Bilgisayar basinda uzun sure calisan kullanicilar icin ekran konumu; boyun,
omuz, sirt ve goz yorgunlugu acisindan onemli bir ergonomi degiskenidir.
OSHA'nin bilgisayar is istasyonu rehberinde monitorun dogrudan kullanicinin
onunde bulunmasi, en az 20 inc uzaklikta konumlandirilmasi ve ust satirinin
goz hizasinda veya biraz altinda olmasi onerilmektedir. Ayni rehberde tercih
edilen izleme uzakligi yaklasik 50-100 cm araligi olarak verilmektedir [1].
CCOHS de monitor konumunun yanlis ayarlanmasinin kullaniciyi one egilme,
bas-boyun pozisyonunu bozma, goz yorgunlugu ve kas-iskelet rahatsizliklari
gibi sorunlara zorlayabilecegini belirtmektedir [2].

Bu calisma, klasik sabit monitor kolu veya manuel ayarlanabilir ekran
tutucularindan farkli olarak kullanicinin yuz konumundaki degisime gore ekran
tutucunun konumunu otomatik olarak duzeltmeyi hedeflemektedir. Dolayisiyla
temel problem, bir goruntu geri beslemesinden elde edilen yuz merkezi ve
goreli uzaklik bilgisini robot kol hareketine cevirmektir. Bu problem,
ergonomi ve goruntu tabanli robot kontrol alanlarinin kesistigi uygulamali bir
prototip problemi olarak degerlendirilebilir.

## 2. Gercek Zamanli Bilgisayarli Goru ve OpenCV

OpenCV, gercek zamanli goruntu isleme uygulamalarinda yaygin kullanilan acik
kaynakli bir kutuphanedir. Bradski'nin OpenCV kutuphanesini tanittigi calisma,
kutuphanenin akademik ve endustriyel bilgisayarli goru uygulamalarinda
tekrar kullanilabilir algoritmalar sunmasi acisindan temel kaynaklardan biri
olarak kabul edilmektedir [3]. RobotKOL projesinde OpenCV, telefon IP kamera
goruntusunun alinmasi, karelerin islenmesi, yuz algilama modeline aktarilmasi
ve goruntu tabanli kontrol dongusunun gercek zamanli calismasi icin temel
altyapi olarak kullanilmaktadir.

Bu tur sistemlerde goruntu isleme yalnizca algilama amacli degil, ayni zamanda
kontrol dongusunun girdi kaynagi olarak kullanilir. Bu nedenle kare isleme
hizi, gecikme, goruntu kaybi, ag baglantisinin kopmasi ve goruntu
kalitesindeki degisimler robot hareket davranisini dogrudan etkiler. Bu
calismada telefon IP kamera kullanimi, ozel kamera donanimi gerektirmeden
prototip gelistirmeyi kolaylastirmaktadir; buna karsilik kablosuz ag gecikmesi
ve goruntu akisi kopma riskleri yazilim tarafinda yeniden baglanma ve durum
izleme mekanizmalariyla ele alinmalidir.

## 3. Yuz Algilama Yaklasimlari

Yuz algilama literaturunde klasik yontemlerden derin ogrenme tabanli
yontemlere dogru belirgin bir gelisim vardir. Viola ve Jones tarafindan
onerilen hizli nesne algilama yaklasimi, Haar-benzeri ozellikler, integral
goruntu ve cascade siniflandirici yapisi ile gercek zamanli yuz algilamanin
klasik temelini olusturmustur [4]. Bu yontem dusuk hesaplama maliyeti
nedeniyle uzun sure yaygin kullanilmis, ancak aydinlatma, yuz acisi ve
karmaşık arka plan gibi durumlarda modern derin ogrenme tabanli yontemlere
gore sinirli kalmistir.

Modern yuz algilama sistemleri, tek asamali derin sinir aglari ve mobil
cihazlarda calisabilecek hafif modeller uzerine yogunlasmistir. BlazeFace,
mobil GPU'larda cok dusuk gecikmeyle yuz algilama yapabilmek icin
tasarlanmis hafif bir yuz algilayici olarak one cikmaktadir [5]. MediaPipe
Face Detector gorevi de yuzleri goruntu veya video icinde tespit etmek icin
hazir bir Python arayuzu sunmaktadir [6]. RobotKOL projesinde MediaPipe
tabanli yuz algilamanin tercih edilmesi; hazir model, dusuk gelistirme
maliyeti, gercek zamanli calisma ve yuz kutusu merkez/olcek bilgilerinin
dogrudan kontrol algoritmasina aktarilabilmesi nedenleriyle uygundur.

Burada onemli bir ayrim vardir: Bu proje yuz tanima degil, yuz algilama ve
takip projesidir. Yani sistem kullanicinin kimligini belirlemeyi hedeflemez;
yalnizca goruntu icinde bir yuzun konumu ve boyutunu takip eder. Bu tercih,
gizlilik ve sistem karmasikligi acisindan avantajlidir. Kimlik tanima,
veri seti, biyometrik dogrulama ve etik riskler gerektiren ayri bir problemdir.

## 4. MediaPipe ve Algilama Pipeline'i

MediaPipe, algilama uygulamalarini grafik tabanli islem bilesenleriyle
olusturmak icin gelistirilmis bir algilama pipeline framework'udur. Lugaresi
ve arkadaslari, MediaPipe'in model cikarimi, medya isleme, veri donusumu ve
performans olcumu gibi bilesenleri yeniden kullanilabilir bir yapiya
getirdigini belirtmektedir [7]. Bu ozellik, RobotKOL gibi prototip
sistemlerde hizli deneme, farkli kamera kaynaklarini test etme ve model
ciktisini kontrol algoritmasina baglama acisindan avantaj saglar.

RobotKOL sisteminde MediaPipe Face Detector tarafindan uretilen temel
ozellikler sunlardir:

- Yuz tespit guven skoru
- Yuz sinir kutusu
- Yuz merkezinin normalize goruntu koordinatlari
- Yuz kutusu yuksekliginin goruntu yuksekligine orani

Bu ozellikler dogrudan robot kontrol girdisine donusturulur. Yuz merkezi
goruntu merkezinden saga veya sola kayarsa J1 yaw ekseniyle kadraj yatayda
duzeltilir. Yuz merkezi hedef noktadan yukari veya asagi kayarsa J2/J3/J4
eksenleriyle dikey kadraj ve tasiyici yonelimi duzeltilir. Yuz kutusu
goruntude kuculurse kullanicinin uzaklastigi, buyurse yaklastigi varsayilir.
Bu son bilgi mutlak uzaklik olcumu degildir; tek kamerali sistemlerde metrik
derinlik bilgisi dogrudan elde edilmediginden goreli uzaklik geri beslemesi
olarak kullanilir.

## 5. Tek Kamera ile Goreli Uzaklik Tahmini

Bu projede ToF veya stereo kamera bulunmadigi icin kullanicinin uzakligi
dogrudan milimetre veya santimetre cinsinden olculmez. Bunun yerine yuzun
goruntude kapladigi alan veya yukseklik orani kullanilir. Kamera goruntusunde
aynı kisinin yuzu daha kucuk gorunuyorsa kullanici kameradan uzaklasmis, daha
buyuk gorunuyorsa yaklasmis kabul edilir. Bu yaklasim, metrik mesafe yerine
goruntu ozelligine dayali kontrol saglar.

Bu varsayimin sinirliligi, kisiye gore yuz boyutunun degismesi, kameraya
yaklasirken bas acisinin degismesi, kismi kapanma ve lens perspektifi gibi
etkenlerdir. Bu nedenle tezde uzaklik kontrolu "goreli uzaklik" veya "goruntu
olcegi tabanli yaklasma/uzaklasma kontrolu" olarak adlandirilmalidir. Bu ifade,
gercek mesafe sensoru varmis gibi yanlis bir iddia olusmasini engeller.

## 6. Goruntu Tabanli Servo Kontrol

RobotKOL'un kontrol problemi, literaturde goruntu tabanli servo kontrol
(Image-Based Visual Servoing, IBVS) yaklasimiyla iliskilidir. Hutchinson,
Hager ve Corke'un klasik tutorial calismasi, visual servoing'i goruntu
sensorunden elde edilen geri besleme ile robot hareketinin kontrol edilmesi
olarak ele alir [8]. IBVS yaklasiminda robotun hedefi mutlaka 3B konum olarak
hesaplanmaz; bunun yerine goruntu uzerindeki hata degiskenleri dogrudan
kontrol girdisi olabilir.

RobotKOL projesinde kullanilan hata degiskenleri sunlardir:

- Yatay hata: yuz merkezi x koordinati ile hedef x noktasi farki
- Dikey hata: yuz merkezi y koordinati ile hedef y noktasi farki
- Olcek hatasi: yuz kutusu yukseklik orani ile hedef yuz orani farki

Bu hata degiskenleri robot eklemlerine kucuk artimsal komutlar olarak
aktarilir. Bu yapi, tam ters kinematik cozumu gerektiren metrik 3B hedefleme
yerine daha basit ve guvenli bir goruntu geri beslemeli kontrol yaklasimi
sunar. Prototip asamasinda bu karar dogrudur; cunku sistemin amaci belirli
bir nesneyi hassas koordinatta yakalamak degil, ekrani kullanicinin yuzune
gore uygun kadraj ve goreli uzaklikta tutmaktir.

## 7. Pan-Tilt ve Aktif Kamera/Yuz Takip Sistemleriyle Iliski

Literaturde yuz takip sistemlerinin onemli bir kismi pan-tilt kamera
platformlari uzerinde gelistirilmistir. Bu sistemlerde kamera, tespit edilen
yuzun goruntu merkezinde kalmasi icin yatay ve dikey eksenlerde hareket eder.
Yeni calismalarda derin ogrenme tabanli yuz algilama ile PID veya benzeri
denetleyicilerin birlestirildigi pan-tilt sistemler gorulmektedir [9].

RobotKOL bu sistemlere benzer sekilde goruntu merkezleme problemi cozer;
ancak yalnizca kamerayi dondurmaz. Kamera ve ekran/telefon tasiyicisi robot
kolun ucunda birlikte bulundugu icin sistem, kullaniciya bakan ekranin
konumunu da degistirir. Bu fark, calismayi klasik pan-tilt kamera takibinden
ayirir. Bu nedenle tezde proje "aktif kamera" degil, "kamera tabanli otonom
ekran konumlandirma robot kolu" olarak tanimlanmalidir.

## 8. Robot Kol Donanimi ve Gercek Zamanli Alt Kontrol

RobotKOL sisteminde yuksek seviye goruntu isleme ve karar verme PC uzerinde,
gercek zamanli motor kontrolu ise Teensy 4.0 uzerinde yurutulmektedir. Bu
ayrim robotik sistemlerde yaygin bir mimari karardir: goruntu isleme daha
yuksek islemci kaynagi isterken, step motor surme dongusu kararlı zamanlama
gerektirir.

Teensy 4.0, yuksek hizli mikrodenetleyici yapisi nedeniyle step/direction
sinyalleri, servo kontrolu ve seri haberlesme gibi zamanlamaya duyarlı
gorevler icin uygundur [10]. TMC2209 surucusu ise iki fazli step motorlar icin
STEP/DIR arayuzu, mikro adimlama, UART ayarlama, sessiz calisma modlari ve
akim sinirlama ozellikleri sunar [11]. Bu ozellikler, masaustu robot kol gibi
düsük hizli fakat kontrollu hareket gerektiren sistemlerde tercih sebebidir.

Eklem pozisyon geri bildirimi icin AS5600 manyetik aci sensoru kullanilmaktadir.
AS5600, 12 bit cozunurluklu temassiz mutlak aci olcumu saglar ve I2C
arayuzuyle okunabilir [12]. Birden fazla AS5600 ayni sabit I2C adresini
kullandigi icin PCA9548A gibi cok kanalli I2C anahtarlari gereklidir. PCA9548A,
bir upstream I2C hattini sekiz ayri downstream kanala ayirarak ayni adrese
sahip cihazlarin farkli kanallarda kullanilmasini saglar [13].

Bu donanim bilesenleri birlikte ele alindiginda sistem su ilkeye dayanir:
PC goruntu tabanli hedef davranisi hesaplar, Teensy ise bu davranisi
deterministik motor hareketine cevirir.

## 9. Encoder Kalibrasyonu ve Boot-Once Homing

AS5600 mutlak aci sensorleri tek tur 0-360 derece motor safti acisi verir.
RobotKOL gibi redüksiyonlu step motor sistemlerinde bu veri, tam cok turlu
mutlak eklem pozisyonu yerine baslangic referansi ve faz kontrolu icin daha
uygundur. Bu nedenle projede boot-once homing yaklasimi kullanilmistir:
robot dik referans pozdayken encoder degerleri `raw_zero` olarak kaydedilir;
acilista bu degerlerle mevcut pozisyon referansa hizalanir; hareket sirasinda
ana pozisyon takibi step sayaci uzerinden yapilir.

Bu yaklasimin avantaji, surekli encoder okuma kaynakli I2C kilitlenmesi veya
zamanlama sorunlarinin step motor dongusunu bozmasini engellemesidir.
Sinirliligi ise encoderin tam cok turlu pozisyon bilgisi vermemesidir. Tezde
bu konu "tam kapali cevrim servo kontrol" olarak degil, "baslangic referans
kalibrasyonu ve guvenli pozisyon hizalama" olarak tanimlanmalidir.

## 10. Guc, Tork ve Mekanik Sinirlar

Robot kolun ucunda telefon/ekran tasiyici bulundugu icin mekanik yuk, ozellikle
J2 ve J3 eksenlerinde tork gereksinimini artirir. Step motorlu ve redüksiyonlu
dusuk maliyetli sistemlerde, motor akimi ve besleme voltaji arttirilsa bile
mekanik agirlik merkezi uygun degilse eklemler zorlanabilir. Bu nedenle kontrol
algoritmasi yalnizca goruntu hatasini azaltmayi degil, ayni zamanda mekanik
olarak daha guvenli pozlarda hareket etmeyi hedeflemelidir.

RobotKOL'da bu gereksinim su tasarim kararlarina yansimistir:

- Hareket komutlari kucuk artimlarla verilir.
- J3 icin hiz ve ivme dusuk tutulur.
- Servo 2 arizali/dengesiz kabul edildiginde devre disi birakilir.
- Yuz kaybinda robot hareketi durdurulur veya hedef korunur.
- Web dashboard uzerinden baslat/durdur ve acil durdurma desteklenir.
- Encoder boot-zero ile acilis pozisyonu dogrulanir.

Bu kararlar, prototipin insan yakininda calismasi nedeniyle guvenlik acisindan
kritiktir.

## 11. Web Dashboard ve Denetimli Otonomi

Otonom sistemlerde kullanicinin sistemi baslatabilmesi, durdurabilmesi,
telemetriyi izleyebilmesi ve hata durumlarini gorebilmesi pratik acisindan
onemlidir. RobotKOL'da web dashboard; telefon kamera akisini, otonom mod
durumunu, yuz takip loglarini, Teensy baglantisini ve baslat/durdur
komutlarini bir araya getirir. Bu yapi, sistemi tamamen kontrolsuz otonom
calistirmak yerine denetimli otonomiye yaklastirir.

Telefon IP kamera akisi ag baglantisina bagli oldugundan, dashboard tarafinda
baglanti durumu ve otomatik yeniden deneme mekanizmasi bulunmasi gerekir.
Bu ozellik, goruntu kaybi durumunda sistemin robotu hareket ettirmeye devam
etmesini engelleyen guvenlik mantigiyle birlikte dusunulmelidir.

## 12. Literatürde Bosluk ve RobotKOL'un Katkisi

Literaturde yuz takipli pan-tilt kamera sistemleri, robotik visual servoing
calismalari ve ergonomik monitor konumlandirma rehberleri ayri ayri
bulunmaktadir. Ancak dusuk maliyetli bir masaustu robot kolun, telefon IP
kameradan alinan yuz bilgisiyle ekran/telefon tasiyiciyi kullaniciya gore
otonom olarak konumlandirmasi daha ozel bir uygulama alanidir.

RobotKOL'un katkisi su noktalarda ozetlenebilir:

1. Düsük maliyetli NEMA17 + TMC2209 + Teensy tabanli robot kol donanimi ile
   kamera tabanli otonom ekran konumlandirma hedeflenmistir.
2. Sistem kimlik tanima yapmadan, yalnizca yuz konumu ve yuz boyutu oranini
   kullanarak gizlilik acisindan daha sinirli bir algilama modeli kurmustur.
3. Metrik uzaklik sensoru olmadan, tek kamera goruntusundeki yuz olcegi goreli
   uzaklik geri beslemesi olarak kullanilmistir.
4. Robot hareketi dogrudan buyuk hedef pozisyonlarla degil, kucuk artimsal
   komutlarla ve kayip-yuz/stop guvenlik durumlariyla sinirlandirilmistir.
5. PC tabanli goruntu isleme ile Teensy tabanli gercek zamanli motor kontrolu
   ayrilarak uygulanabilir bir prototip mimarisi olusturulmustur.

## 13. Tezde Kullanilacak Ana Kaynaklar

[1] OSHA. "Computer Workstations - Monitors." Occupational Safety and Health
Administration. https://www.osha.gov/etools/computer-workstations/components/monitors

[2] CCOHS. "Office Ergonomics - Positioning the Monitor." Canadian Centre for
Occupational Health and Safety. https://www.ccohs.ca/oshanswers/ergonomics/office/monitor_positioning.html

[3] Bradski, G. (2000). "The OpenCV Library." Dr. Dobb's Journal of Software
Tools. https://cir.nii.ac.jp/crid/1574231875186611456

[4] Viola, P., & Jones, M. (2001). "Rapid Object Detection using a Boosted
Cascade of Simple Features." CVPR. https://www.cs.utexas.edu/~grauman/courses/spring2007/395T/papers/viola_cvpr2001.pdf

[5] Bazarevsky, V. et al. (2019). "BlazeFace: Sub-millisecond Neural Face
Detection on Mobile GPUs." arXiv:1907.05047. https://arxiv.org/abs/1907.05047

[6] Google AI Edge. "Face detection guide for Python." MediaPipe Solutions.
https://ai.google.dev/edge/mediapipe/solutions/vision/face_detector/python

[7] Lugaresi, C. et al. (2019). "MediaPipe: A Framework for Building
Perception Pipelines." arXiv:1906.08172. https://arxiv.org/abs/1906.08172

[8] Hutchinson, S., Hager, G. D., & Corke, P. I. (1996). "A tutorial on visual
servo control." IEEE Transactions on Robotics and Automation, 12(5), 651-670.
https://doi.org/10.1109/70.538972

[9] "Modeling and Control of a Pan-Tilt Servo System for Face Tracking Using
Deep Learning and PID." MDPI Engineering Proceedings, 2025.
https://www.mdpi.com/2673-4591/113/1/75

[10] PJRC. "Teensy 4.0." https://www.pjrc.com/store/teensy40.html

[11] Analog Devices. "TMC2209 Silent Stepper Motor Driver."
https://www.analog.com/en/products/TMC2209.html

[12] ams OSRAM. "AS5600 Position Sensor."
https://ams-osram.com/products/sensors/position-sensors/ams-as5600-position-sensor

[13] NXP Semiconductors. "PCA9548A - Eight-channel I2C-bus switch with reset."
https://www.nxp.com/products/interfaces/ic-spi-i3c-interface-devices/ic-i3c-multiplexers-switches/eight-channel-ic-bus-switch-with-reset%3APCA9548A

## 14. Tez Icin Onerilen Literatur Bolumu Basliklari

Final tezde literatur bolumu su basliklarla yazilabilir:

1. Bilgisayar ekran ergonomisi ve otomatik konumlandirma ihtiyaci
2. Gercek zamanli goruntu isleme ve OpenCV
3. Yuz algilama yontemleri: klasik yaklasimlardan MediaPipe/BlazeFace'e
4. Tek kamera ile yuz merkezi ve goreli uzaklik takibi
5. Goruntu tabanli servo kontrol ve robot hareketine geri besleme
6. Dusuk maliyetli robot kol donanimi ve mikrodenetleyici tabanli kontrol
7. Encoder kalibrasyonu, step motor kontrolu ve guvenlik sinirlari
8. RobotKOL'un literaturdeki konumu

