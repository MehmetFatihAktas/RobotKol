# RobotKOL - Mekanik Olcu Formu (ESKİ / DEPRECATED)

> **Bu dosya artık geçerli değil.** 2026-06-04 oturumunda kullanıcı tüm
> ölçüleri yeniden, sıfırdan, fiziksel cetvelle aldı. Burada yazan
> sayılar (özellikle Y offset'leri ve J4→S1 vektörü) gerçek geometriyle
> uyuşmuyor.
>
> **Geçerli kaynak:** `13_mekanik_olcu_FINAL.md` (vector-link model,
> sıfır pozda kamera (150, 140, 780) mm). `pc_host/autonomy/kinematics.py`
> ve `pc_host/autonomy/config/phone_ip_teensy.example.json` aynı sayıları
> kullanıyor.
>
> Bu dosya tarihçe için saklanıyor; FK, IK, sim veya konfigürasyon
> için kullanma.

---

Bu dosya WP0 mekanik ve guvenlik veri toplama icin canli kayit dosyasidir.
Olculer geldikce FK/IK, payload moment hesabi ve park guvenligi icin
tamamlanacak.

## 1. Genel

- Kamera: telefon kamerasi IP kamera olarak PC'ye gelecek
- Raspberry Pi kamera karari: iptal edildi
- Aktif goruntu kaynagi: telefon kamerasi
- Uc cihaz: telefon/tablet tasiyici; modelde monitor varsayimi olarak
  kullanilacak
- Bildirilen tablet agirligi: 0.4 kg
- Uc cihaz durumu: telefon tutucu uc servoya baglanacak; ilk modelde telefon
  ekran/monitor yuku ve kamera kaynagi olarak kabul edilecek.
- Aktuatorler: 4 adet NEMA step motor + ucta 2 adet servo
- Platform: tahta yuzeyi, XY duzlemi
- Z ekseni: tahta yuzeyinden yukari
- Kullanici konumu: robotu +Y yonunden goruyor olacak
- Gecici sifir pozu: kolun dik pozisyonu

## 2. Platform ve Base

- J1 taban temas merkezi: x = 80 mm, y = 80 mm
- J1 donme ekseni yuksekligi: z = 100 mm
- Not: x/y olcusu tabanin tahta yuzeyine temas eden merkezinden alindi.
- Olcu birimi notu: Kullanici son koordinatlari cm verdi; burada mm'ye
  cevrilerek kaydedildi.

## 3. Eklem ve Link Olculeri

### Mutlak eksen koordinatlari

Dik pozisyonda bildirilen eksen merkezleri. Foto kullanilmadi; foto yalnizca
bilgi amaclidir.

```text
J1 eksen merkezi: x = 80 mm,  y = 80 mm,  z = 100 mm
J2 eksen merkezi: x = 80 mm,  y = 80 mm,  z = 150 mm
J3 eksen merkezi: x = 80 mm,  y = 125 mm, z = 330 mm
J4 eksen merkezi: x = 80 mm,  y = 80 mm,  z = 510 mm
J4 dik varsayimli sabit uc noktasi: x = 80 mm, y = 100 mm, z = 650 mm
```

Turetilen goreli vektorler:

```text
J1 -> J2: dx = 0 mm, dy = 0 mm,   dz = 50 mm
J2 -> J3: dx = 0 mm, dy = 45 mm,  dz = 180 mm
J3 -> J4: dx = 0 mm, dy = -45 mm, dz = 180 mm
J4 -> sabit uc noktasi: dx = 0 mm, dy = 20 mm, dz = 140 mm
```

Turetilen merkezden merkeze dogrusal mesafeler:

```text
J1 -> J2: 50.0 mm
J2 -> J3: yaklasik 185.5 mm
J3 -> J4: yaklasik 185.5 mm
J4 -> sabit uc noktasi: yaklasik 141.4 mm
```

### J2 omuz

- J2 omuz ekseni tahta yuzeyinden yukseklik: 150 mm
- J1 donme ekseninden J2 omuz eksenine yatay mesafe: 0 mm
- J1 donme ekseninden J2 omuz eksenine dikey mesafe: 50 mm
- J2 link uzunlugu: 180 mm
- Not: J2 -> J3 vektorunde motor/aktuator yerlesimi nedeniyle +Y yonunde
  yaklasik 45 mm kayma gorunuyor.
- Not: J2 linki kullanici tarafindan 180 mm olarak bildirildi; koordinatlara
  gore merkezden merkeze dogrusal mesafe yaklasik 185.5 mm.

### J3 dirsek

- J3 yapisi J2'ye benzer.
- J3 link uzunlugu: 180 mm
- Not: J3 -> J4 vektorunde motor/aktuator kaymasi J2'nin ters tarafina,
  yani -Y yonune yaklasik 45 mm olarak kaydedildi.
- Not: Koordinatlara gore merkezden merkeze dogrusal mesafe yaklasik 185.5 mm.
- Mekanik gorsel notu: Bir link ekleme bir motor yuzunden baglanirsa,
  sonraki link ayni eklemin merkezinden degil motorun karsi yuzunden devam
  eder. Bu nedenle sim modelinde eklem merkezleri kinematik hesap icin
  korunur, fakat gorsel link baglantilari gelen/cikan yuz olarak ayrilir.

### J4 bilek / ekran tasiyici

- J4 yapisi J2'ye benzer.
- J4 link uzunlugu: 140 mm
- J4 dik varsayimli sabit uc noktasi: x = 80 mm, y = 100 mm,
  z = 650 mm
- Not: J4 -> sabit uc noktasi vektorunde +Y yonunde yaklasik 20 mm offset
  gorunuyor.
- Not: Koordinatlara gore J4 -> sabit uc noktasi dogrusal mesafe yaklasik
  141.4 mm.
- Yeni ust uc olcumlerine gore J4/4. NEMA -> 1. servo ucu vektoru:
  x = 0 mm, y = -20 mm, z = +140 mm. Bu veri ust uc sim modelinde yeni
  ana varsayim olarak kullanilacak.
- Buna gore referans pozda 1. servo ucu yaklasik x = 80 mm, y = 60 mm,
  z = 650 mm noktasina gelir.

### Uc servo grubu ve telefon/monitor tasiyici

- J4 ucunda 2 adet servo bulunuyor.
- Servo grubu telefon koyma/tutma yerini tasiyacak.
- Telefon tutucu, modelde monitor/screen tasiyici olarak varsayilacak.
- Telefon kamerasi ayni zamanda otonom takip icin IP kamera goruntu kaynagi
  olacak.
- Yesil telefon tepsisi yatay konumda kabul edilecek; dik monitor plakasi
  gibi modellenmeyecek.
- Yesil tepsi bildirilen olcusu: en 100 mm, boy 195 mm, kalinlik/yukseklik
  25 mm.
- Modelde tepsinin uzun tarafi 195 mm olarak yatay/genis eksene, kisa
  derinligi 100 mm olarak ileri eksene yerlestirilecek.
- Ahsap plaka yalnizca tepsiyi tutan mekanik baglanti parcasi olarak kabul
  edilecek; kinematikte ana olcu sayilmayacak.
- Bildirilen servo yonleri:
  - Ilk/ust servo ekseni veya cikis yonu: +Z yonune bakiyor
  - En uc servo/tutucu yonu: +Y yonune bakiyor
- Yeni bildirilen ust uc offsetleri:
  - 4. NEMA/J4 -> 1. servo ucu: x = 0 mm, y = -20 mm, z = +140 mm
  - 1. servo -> 2. servo: x = +15 mm, y = 0 mm, z = +55 mm
  - 2. servo -> ahsap/yesil tutacak baglanti noktasi: x = 0 mm,
    y = 0 mm, z = +55 mm
- Yeni tepsi ucu olcumu:
  - Tutacak -> yesil tepsi on uc orta hatti: x = -15 mm, y = +100 mm,
    z = +30 mm
  - Dik pozda yesil tepsi on uc orta hatti: x = 80 mm, y = 160 mm,
    z = 790 mm
- Sim modelinde S1 ve S2 noktasi servo govde merkezi degil, servo
  horn/saft referans noktasi olarak kabul edilir. MG996R govdesi bu noktadan
  geriye dogru offsetli cizilir.
- J4 -> S1 gecisindeki siyah gorunen S1 govde/spacer kalinligi sim
  gorselinde yaklasik 20 mm olarak cizilir.
- Not: Bu yonler gecici mekanik kayittir. Servo eksen merkezleri, horn
  offsetleri ve telefon tutucu merkezi olculunce FK/IK modeline net olarak
  eklenecek.

## 4. Modelleme Notu

Ilk FK/IK modelinde ideal planar varsayim kullanilabilir; fakat yeni verilen
mutlak koordinatlar J2 -> J3 ve J3 -> J4 arasinda +/-45 mm Y offset oldugunu
gosteriyor. Bu offsetler ihmal edilirse tablet merkez pozisyonunda 45 mm
seviyesinde hata olabilir.

## 5. Sifir Pozu ve Yonler

- Gecici sifir pozu: dik pozisyon
- Gecici joint sifirlari: J1 = 0 deg, J2 = 0 deg, J3 = 0 deg, J4 = 0 deg
- Kullanici yonu: +Y tarafindan robota bakiyor
- Referans pozda J2 hareketli mil ucu: +Y yonune bakiyor
- Referans pozda J3 hareketli mil ucu: -Y yonune bakiyor
- Referans pozda J4 hareketli mil ucu: +Y yonune bakiyor
- Uc servo grubu referans yonu:
  - Ilk/ust servo: +Z yonune bakiyor
  - En uc servo/telefon tutucu: +Y yonune bakiyor
- J1 ekseni: +Z yonunde dikey taban ekseni
- J1 pozitif donus: +Y tarafindan bakinca saat yonunun tersi
- J1 +90 deg durumunda bildirilen yonler:
  - J2 hareketli mil ucu: -X yonune bakar
  - J3 hareketli mil ucu: +X yonune bakar
  - J4 hareketli mil ucu: -X yonune bakar
- Sag el kurali ile gecici pitch pozitif yonleri:
  - J2 eksen yonu: +Y; J2 pozitif: link +X tarafina egilir
  - J3 eksen yonu: -Y; J3 pozitif: link/uc -X tarafina egilir
  - J4 eksen yonu: +Y; J4 pozitif: uc +X tarafina egilir
- Not: Bu isaretler 1-2 deg jog testiyle dogrulanacak. Motor komutu ters
  giderse yazilimda ilgili joint sign'i -1 yapilarak duzeltilecek.

### Dik poz global konumlari

Asagidaki degerler sifir/dik poz icin global koordinatlardir. Birim cm'dir.
NEMA satirlari eklem/eksen merkezi olarak kaydedilir.

```text
J1 NEMA:     x = 8.0 cm, y = 8.0 cm,  z = 10.0 cm
J2 NEMA:     x = 8.0 cm, y = 8.0 cm,  z = 15.0 cm
J3 NEMA:     x = 8.0 cm, y = 12.5 cm, z = 33.0 cm
J4 NEMA:     x = 8.0 cm, y = 8.0 cm,  z = 51.0 cm
S1 servo:    x = 8.0 cm, y = 6.0 cm,  z = 65.0 cm
S2 servo:    x = 9.5 cm, y = 6.0 cm,  z = 70.5 cm
Tutacak:        x = 9.5 cm, y = 6.0 cm,  z = 76.0 cm
Tepsi uc orta:  x = 8.0 cm, y = 16.0 cm, z = 79.0 cm
```

### Gecici guvenli yazilim limitleri

Ilk testler icin dar limitler kullanilacak:

```text
J1: min = -45 deg, max = +45 deg
J2: min = -20 deg, max = +20 deg
J3: min = -20 deg, max = +20 deg
J4: min = -20 deg, max = +20 deg
```

Not: Bu limitler mekanik hard-stop degil, ilk yazilim guvenlik limitidir.
Gercek mekanik limitler, kablo gerilimi, carpma ve payload testlerinden sonra
ayri olarak olculecek.

## 6. Encoder ve Kalibrasyon Notlari

- TMC2209 suruculer step/dir komutlarini uygular; kendi basina mutlak eklem
  pozisyonunu bilmez.
- Stepper motor acik cevrimdir. Step kacirma olursa yalnizca step sayacina
  bakarak gercek pozisyon bilinemez.
- AS5600 encoderlar Teensy tarafinda mutlak aci bilgisi verir. Bu bilgi
  kullanilarak `q_step_deg` ve `q_enc_deg` karsilastirilmalidir.
- Robot kendi kendini guvenilir kalibre edebilmek icin en az bir fiziksel
  referansa ihtiyac duyar:
  - mekanik home noktasi,
  - limit switch,
  - park cradle/destek pozu,
  - veya elle belirlenmis guvenli sifir pozu + encoder zero kaydi.
- Ilk asamada dik pozisyon sifir kabul edilecek ve her encoder icin bu pozdaki
  `raw_zero` degeri kaydedilecek.
- Sonraki firmware/Pi guvenlik mantigi:
  - `q_step_deg`: step sayacindan hesaplanan komutlu aci
  - `q_enc_deg`: AS5600'den hesaplanan gercek aci
  - `q_err_deg = q_enc_deg - q_step_deg`
  - `abs(q_err_deg)` esik ustune cikarsa `soft_stop + hold + fault`
- Bu sistemde suruculer encoder'a duyarli degil; duyarlilik Teensy firmware'de
  encoder okuma ve fault mantigi ile kurulacak.

## 7. Eksik Kritik Veriler

- Telefon tutucu/monitor varsayim noktasi olculecek
- Telefon kamerasi ile tutucu/ekran merkezi arasindaki offset olculecek
- Uc servo eksen merkezleri ve horn offsetleri olculecek
- Telefon/tablet yerlestirme ve cihaz merkezi offset'i sonraki fazda olculecek
- Telefon/tablet/mount toplam agirligi
- Payload agirlik merkezi
- J2/J3/J4 pozitif pitch donus yonleri jog testiyle dogrulanacak
- Encoder raw_zero degerleri
- Mekanik hard-stop limitleri
- Park pozu
- Enerjisiz geri surulme testi
