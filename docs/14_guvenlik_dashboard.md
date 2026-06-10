# RobotKOL Local Safety Dashboard

## Amac

Bu dashboard PC uzerinde lokal calisir ve Teensy ile USB-Serial uzerinden
konusur. Gorevleri:

- Batarya voltajini izlemek.
- Dusuk voltajda ekranda alarm vermek.
- Kritik voltajda otomatik `park` komutu gondermek.
- `hold`, `soft_stop`, `E-STOP`, `enable/disable` komutlarini tek panelde toplamak.

## Calistirma

```powershell
.\start_safety_dashboard.ps1
```

Arayuz:

```text
http://127.0.0.1:8790
```

## Batarya Olcumu Icin Donanim

Teensy batarya voltajini dogrudan bilemez. A0 pinine voltaj bolucu gerekir.
Varsayilan oran `11.0` olarak ayarlandi.

Onerilen bolucu:

```text
BAT+ ---- 100k ----+---- A0
                   |
                  10k
                   |
GND ---------------+
```

Kurallar:

- Teensy GND, TMC GND ve batarya GND ortak olmali.
- A0 pini 3.3V uzerine cikmamali.
- 100k/10k bolucude oran yaklasik 11.0 olur.
- 24V batarya A0 tarafinda yaklasik 2.18V yapar.
- Sensor bagli degilken dashboard'da `Sensor` kapali kalmali.

## Esikler

Baslangic esikleri:

- Uyari: `10.8V`
- Kritik / auto-park: `10.2V`
- Kesme: `10.0V`

Kritik seviyede dashboard `park` gonderir. Firmware tarafinda batarya sensoru
aktifse ayni kritik seviyede firmware de `park` istegi olusturabilir.

## Park Modu

Firmware `park` komutu su an J1/J2/J3/J4 icin `0,0,0,0` pozuna gider.
Bu, mevcut sifir/dik referans poza gore guvenli baslangic parkidir.

Daha iyi bir mekanik park pozu belirlenirse `PARK_DEG` sabitleri firmware'de
degistirilmeli.

## Onemli Guvenlik Notu

Ani guc kesilirse step motorlar tutma torkunu kaybeder. Yazilim bunu tek basina
engelleyemez. Gercek guvenli kapanis icin en az bir mekanik cozum gerekir:

- yay/counterbalance,
- mekanik kilit veya fren,
- motor beslemesini kisa sure tutacak UPS/supercap,
- dusuk voltaj erken algilama ve park icin yeterli enerji rezervi.

Bu dashboard sadece voltaj dususunu erken yakalayip park komutu vermek icin
tasarlandi; fiziksel fren yerine gecmez.
