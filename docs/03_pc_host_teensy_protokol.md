# RobotKOL - PC Host <-> Teensy Haberlesme Protokolu

## Fiziksel Katman

- **Ana baglanti:** USB (PC USB <-> Teensy USB-Micro)
- Teensy Windows'ta `COMx`, Linux'ta `/dev/ttyACM0` olarak gorunur
- Baud: önemsiz (Teensy USB yerel hızda)
- Kodlama: UTF-8, satır sonu = `\n`

## Mantıksal Katman

- **Satır bazlı JSON.** Her mesaj tek satır + `\n`.
- PC Host -> Teensy: **komut**
- Teensy -> PC Host: **ack** (her komuta) + **telemetri** (periyodik, 20 Hz)

## PC Host -> Teensy Komutlari

### `move` — eksen pozisyon komutu (mutlak, step cinsinden)

```json
{"cmd":"move","j":[1200,-800,400,0],"v":800,"a":1600}
```

| Alan | Tip | Açıklama |
|------|-----|----------|
| `j`  | int[4] | Hedef microstep (mutlak) |
| `v`  | float | Maks hız (microstep/s), opsiyonel |
| `a`  | float | İvme (microstep/s²), opsiyonel |

### `move_deg` — eklem derecesi cinsinden (önerilen)

Gearbox 28.4:1 bilindiği için Teensy step dönüşümünü kendi yapar. `STEPS_PER_DEG = 252.44`.

```json
{"cmd":"move_deg","j":[45.0,-20.0,60.0,0.0],"v":30.0,"a":60.0}
```

| Alan | Tip | Açıklama |
|------|-----|----------|
| `j`  | float[4] | Eklem açıları (°, mutlak) |
| `v`  | float | Maks eklem hızı (°/s), opsiyonel — 0 ise default |
| `a`  | float | Eklem ivmesi (°/s²), opsiyonel |

### `servo` — servo açı

```json
{"cmd":"servo","s":[90,30]}
```

`s[0]` = servo1/aktif servo, Teensy pin 14. `s[1]` = servo2, su an arizali/bos kabul edildigi icin firmware tarafinda yok sayilir.

### Servo teshis komutlari

```json
{"cmd":"servo_status"}
{"cmd":"servo_center"}
{"cmd":"servo_detach","idx":2}
{"cmd":"servo_attach","idx":2}
```

- `servo_status`: Servo pinlerini, hedef acilari ve attach durumunu dondurur.
- `servo_center`: Iki servoyu 90 dereceye alir.
- `servo_detach`: PWM sinyalini keser. `idx=1` servo1, `idx=2` servo2, `idx=0` veya bos ikisi.
- `servo_attach`: PWM sinyalini tekrar acar ve son hedef aciya yazar.
- Servo 2 su an disabled: `idx=2` komutlari pin 15'i aktif etmez, `servo_status.enabled[1]` false doner.

### `en` — motor enable

```json
{"cmd":"en","on":1}
```

`on=1` motorları tutar, `on=0` serbest bırakır (aktif-düşük EN).

### `stop` — kontrollü durdur

```json
{"cmd":"stop"}
```

Tüm steppers için `stop()` — mevcut ivmeyle yavaşlayıp durur.

### `home` — referans arama (iskelet)

```json
{"cmd":"home"}
```

Şimdilik sadece `currentPosition = 0`; ileride endstop sekansı eklenecek.

### `ping`

```json
{"cmd":"ping"}
```

Yanıt: `{"ack":true,"msg":"pong"}`.

### `scan_i2c` — PCA + encoder varlık taraması

```json
{"cmd":"scan_i2c"}
```

Yanıt örneği:

```json
{"ack":true,"msg":"scan_i2c","pca":true,"channels":[1,2,4,6],"enc":[true,true,true,true]}
```

- `pca=true` ise `0x70` görüldü
- `enc[i]=true` ise ilgili PCA kanalında `0x36` cevap verdi

### `diag` — encoder teşhisi

```json
{"cmd":"diag"}
```

Yanıt örneği:

```json
{
  "ack": true,
  "msg": "diag",
  "t": 4242,
  "en": false,
  "cmd_age_ms": 12,
  "channels": [1,2,4,6],
  "enc_ok": [true,true,true,true],
  "enc_raw": [1024,2030,55,4001],
  "enc_deg": [90.0,178.3,4.8,351.7],
  "enc_agc": [122,118,130,126],
  "enc_mag": [1650,1710,1622,1698],
  "status_md": [true,true,true,true],
  "status_ml": [false,false,false,false],
  "status_mh": [false,false,false,false]
}
```

- `status_md` = mıknatıs algılandı
- `status_ml` = alan zayıf
- `status_mh` = alan güçlü
- `cmd_age_ms` = son geçerli komuttan beri geçen süre

## Teensy -> PC Host Mesajlari

### Ack (her komuttan sonra)

```json
{"ack":true,"msg":"move"}
```

Hata durumunda `ack:false`, `msg` = hata etiketi (`parse_err`, `unknown`, …).

### Telemetri (20 Hz, otomatik yayın)

```json
{
  "t": 128345,
  "enc_deg": [12.3, 45.7, 178.2, 5.0],
  "pos_steps": [11360, -5048, 15146, 0],
  "joint_deg": [45.0, -20.0, 60.0, 0.0],
  "en": true
}
```

| Alan | Açıklama |
|------|----------|
| `t` | Teensy `millis()` |
| `enc_deg` | AS5600 mutlak açı ölçümü (°) — gerçek mekanik |
| `pos_steps` | Stepper komutlu microstep pozisyonu |
| `joint_deg` | Stepper pozisyonu derece cinsinden (gearbox hesabıyla) |
| `en` | Motor enable durumu |



**Kapalı çevrim için:** `joint_deg` komutu ne verdiyse, `enc_deg` gerçekte nereye gittiğini söyler. Fark > eşik ise kayıp var demek.

## PC Host Tarafi Referans (Python)

```python
import json, serial, threading, time

ser = serial.Serial("/dev/ttyACM0", 115200, timeout=0.1)

def reader():
    while True:
        line = ser.readline().decode(errors="ignore").strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        if "ack" in msg:
            print("ACK:", msg)
        elif "enc_deg" in msg:
            # telemetri — ring buffer / state'e yaz
            pass

threading.Thread(target=reader, daemon=True).start()

def send(cmd: dict):
    ser.write((json.dumps(cmd) + "\n").encode())

send({"cmd": "en", "on": 1})
time.sleep(0.1)
send({"cmd": "move", "j": [1600, -800, 0, 0], "v": 800, "a": 1600})
```

## Tasarım Notları

- **Binary protokole geçiş:** 20 Hz telemetri + JSON ~5–10 KB/s, USB için sorun değil. Yük artarsa MessagePack / CBOR / custom binary düşünülür.
- **Watchdog:** PC host, 500 ms içinde ack almazsa yeniden bağlan. Teensy, `500 ms` komut alamazsa `stop()` çağırır ve `enable=0` yapar.
- **Acil durdurma:** PC host tarafında bir flag değişince `stop` + `en:0` arka arkaya gönderilir. Donanımsal E-STOP için Teensy'ye ayrı bir dijital giriş de eklenebilir (pin 20 önerildi).
- **Pozisyon birimi:** Şimdilik step. Üst katman (PC host) step <-> derece dönüşümünü yapar; kalibrasyon PC tarafında JSON'a yazılır. Teensy joint kinematik bilmez.

## Manuel Kontrol Araçları

Repo içinde ROS'suz ilk bring-up için şu araçlar var:

- `pc_host/manual_cli.py` — terminalden `ping`, `scan_i2c`, `diag`, `move_deg`, `servo`
- `pc_host/manual_xbox_bridge.py` — Bluetooth Xbox controller → USB serial Teensy köprüsü

Kurulum:

```bash
python3 -m pip install -r pc_host/requirements-manual.txt
```

İlk doğrulama:

```bash
python3 pc_host/manual_cli.py --port /dev/ttyACM0
```
## Safety Dashboard Ek Komutlari

### `soft_stop` ve `park`

```json
{"cmd":"soft_stop"}
{"cmd":"park","v":3.0,"a":6.0}
```

- `soft_stop`: Tum stepper'lara `stop()` uygular, motor enable durumunu tek basina degistirmez.
- `park`: Motorlari enable eder ve firmware'deki `PARK_DEG` pozuna yavas hareket baslatir.
- Varsayilan `PARK_DEG`: `[0,0,0,0]`.

### `battery_config` ve `battery_status`

```json
{"cmd":"battery_config","enabled":1,"auto_park":1,"divider":11.0,"warn_v":10.8,"critical_v":10.2,"shutdown_v":10.0}
{"cmd":"battery_status"}
```

- `enabled`: A0 batarya voltaj bolucu okumasini acar/kapatir.
- `auto_park`: Kritik voltajda firmware tarafinda park istegini acar/kapatir.
- `divider`: A0 voltaj bolucu orani. 100k/10k icin yaklasik `11.0`.
- `warn_v`: UI uyari seviyesi.
- `critical_v`: auto-park seviyesi.
- `shutdown_v`: hareketi durdurup motor enable kapatma seviyesi.
