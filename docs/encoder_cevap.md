Sorunu encoder/I2C yolunun motor loop’unu aç bırakması veya bus hang’e düşmesi olarak ele alacağım. Teensy Wire timeout, AS5600/PCA davranışı, state-machine okuma ve recovery içeren uygulanabilir kod yamasıyla ilerleyeceğim.

Sağlıklı bir I2C hattında 20 Hz’de 4 encoder okumasının hareketi durdurmaması gerektiğini ayrıca ayıracağım; bu belirti uzun blocking çağrı veya hung bus lehine güçlü kanıt.

14m 6s boyunca düşündüm
A) En olası kök nedenler

Teşhis yönü doğru: enc_disable sonrası aynı hareketin normale dönmesi, USB serial veya TMC2209 komut yolundan çok encoder/I2C yolunun AccelStepper servis çağrılarını aç bırakmasına işaret ediyor. AccelStepper run() her çağrıda en fazla bir adım atar ve “mümkün olduğunca sık”, en azından minimum step aralığında bir kez çağrılmalıdır; bloklanan I2C çağrısı bu modeli doğrudan bozar.

Yazılım
Encoder okuma ana motor loop’u içinde senkron/bloklayıcı yapılıyor. Wire.endTransmission(false) ve Wire.requestFrom() tamamlanana kadar fonksiyon dönmez. Sağlıklı bus’ta bu kısa sürer; fakat NACK, SDA/SCL low, mux arızası, kopuk sensör, noise veya timeout durumunda tek okuma onlarca ms’ye uzayabilir.
Kod gerçekten 20 Hz ile sınırlı olmayabilir. Gösterdiğin snippet tek başına zaman kapısı içermiyor. Bu blok her loop() turunda çalışıyorsa, motor loop’u sürekli I2C işlemine girer. 20 Hz’e alınmış olsa bile hata durumunda 4 encoder × mux seçimi × register write × read zinciri yeterince uzun bloklar üretir.
Hatalı kanala backoff yok. Bir AS5600/mux kanalı cevap vermediğinde firmware aynı kanalı tekrar tekrar deniyorsa, stepper servisinin büyük kısmı timeout beklemekle geçer.
scan_i2c gibi tarama komutları hareket sırasında tehlikeli. I2C scanner tüm adresleri dener; kötü bir kanal seçiliyken veya bus düşükteyken motor loop’unu uzun süre aç bırakabilir.
Teensy 4.x tarafında Wire.setWireTimeout() taşınabilir garanti değil. Arduino AVR Wire kaynaklarında setWireTimeout(timeout, reset_with_timeout) timeout değerini mikrosaniye olarak alır ve tipik timeout için 25 ms notu vardır, fakat daha kısa değerlerin çoğu durumda çalışabileceği belirtilir. Teensy 4.x/PJRC Wire tarafında bu API’ye güvenmemek gerekir; mevcut PJRC Wire sayfası temel beginTransmission/endTransmission/requestFrom API’sini listeler ama timeout API’sini çözüm olarak sunmaz, ayrıca kullanıcıların Teensy Wire’da setWireTimeout bulamadığı açık issue/örnekler var.
I2C bus
SDA veya SCL bazen düşükte kalıyor olabilir. Bu, kopuk/kötü lehimli AS5600 modülü, kısa devre, zayıf pull-up, uzun kablo, motor kablolarından noise veya ground bounce ile olur.
Pull-up yetersiz veya hatalı olabilir. PJRC, Teensy 4.0/4.1 dahili pull-up’larının çok zayıf olduğunu; birkaç chip, uzun hat veya yüksek hızda gerçek pull-up gerektiğini ve çoğu uygulama için 1 kΩ–4.7 kΩ önerildiğini söylüyor.
AS5600 normalde clock stretching yapmaz. Datasheet, AS5600 I2C’de clock stretching olmadığını belirtir. Bu nedenle uzun bekleme “AS5600 yavaş cevap veriyor”dan çok bus elektriksel/protokol problemidir.
100 kHz sağlıklı bus’ta yeterince hızlı olmalı. 4 encoder’ın 20 Hz okunması normalde motoru durdurmamalı. Bu yüzden sorun “I2C bant genişliği az” değil, büyük olasılıkla hata yolunda bloklama veya okumanın her loop’ta yapılması.
PCA9548A
Kötü downstream kanal seçili kalıyorsa upstream bus da kilitlenebilir. PCA9548A seçilen kanalı upstream’e bağlar; kötü kanal seçiliyken SDA düşükte kalırsa Teensy tarafı da etkilenir.
PCA reset hattı bağlanmamışsa recovery zayıf kalır. PCA9548A’nın active-low RESET pini bus fault durumundan kurtarmak için vardır; reset tüm kanalları deselect eder.
Kanal seçimi sonrası milisaniye delay gerekmez. PCA9548A datasheet’e göre kanal, kontrol byte’ından sonra I2C STOP oluşunca aktif olur. Mevcut tcaSelect() içinde Wire.endTransmission() default olarak STOP gönderdiği için doğru yönde.
Her okuma sonrası tcaDisableAll() şart değil. Performans için gereksiz ekstra transaction’dır; fakat bring-up/sunum güvenilirliği için başarılı okuma sonrası tüm kanalları kapatmak, kötü downstream segmentin bus’ta kalma süresini azaltır. Hata recovery için asıl güvenilir yöntem PCA RESET pinidir.
AS5600 mount / manyetik taraf
Manyetik problem tek başına I2C’yi kilitlemez; açı değerini bozar. Off-center mıknatıs, yanlış airgap, çelik mile yapıştırma veya mıknatısın zayıf/güçlü olması MD/ML/MH, AGC ve magnitude ile görünür; fakat I2C timeout’un ana nedeni genelde elektriksel bus problemidir.
Çelik mil alanı bozabilir. AS5600, chip yüzeyine dik Bz bileşeninin düzgün/sinüs benzeri olmasını ister; ferromanyetik çelik bu alanı şöntleyebilir veya bozabilir. Datasheet ayrıca tipik airgap’i 0.5–3 mm, 6 mm magnet için eksen kaçıklığını en fazla 0.25 mm verir.
Güç / kablolama
Stepper akımı I2C hattına noise enjekte ediyor olabilir. Motor faz kabloları ile SDA/SCL paralel gidiyorsa, 3.3 V rail veya GND bounce oluyorsa AS5600 modülleri cevap vermeyi kesebilir.
Her AS5600 yanında lokal decoupling şart. 100 nF yerel kapasitör, kısa GND dönüşü, motor GND akım yolundan ayrı sinyal GND dönüşü ve gerçek pull-up gerekir.
Breakout pull-up toplamı kontrol edilmeli. Upstream ve downstream pull-up’lar paralel olup efektif direnç çok düşerse sürücüler gereksiz akım çeker; çok yüksekse rise time bozulur.
B) İlk yapılacak 5 teşhis adımı
Adım	Ne yap	Beklenen sonuç	Anlamı
1	Firmware’e loop_max_us, i2c_last_us, i2c_max_us, encoder_fail_count, stepper_run_gap_max_us sayaçları ekle. J1 +2° testini encoder açık/kapalı tekrarla.	Sağlıklı durumda tek AS5600 okuması yaklaşık <1–2 ms, 4 kanal toplamı birkaç ms seviyesinde kalmalı. Encoder açıkken 10–50 ms+ bloklar görülürse sorun kesinleşir.	Büyük stepper_run_gap AccelStepper starvation demektir.
2	PCA’yı tamamen çıkarıp her AS5600’ü tek tek Teensy Wire pinlerine kısa kabloyla bağla. Sadece bir encoder okurken J1 +2° testini yap.	Tek encoder direkt bağlıyken hareket normal ve okuma stabilse PCA/kablo/kanal kaynaklıdır. Direkt bağlı tek sensörde de kilitleniyorsa modül, pull-up, güç veya Teensy I2C wiring sorunudur.	PCA öncesi/sonrası ayrımı yapılır.
3	PCA ile her kanalı tek tek test et: sadece kanal 1 bağlı, sonra 2, 4, 6. Scanner sadece seçili kanal için çalışsın.	PCA 0x70 her zaman görünmeli; seçili sağlam kanalda AS5600 0x36 görünmeli. Bir kanalda timeout veya stale değer varsa o segment arızalıdır.	Kötü kablo/modül/kanal izole edilir.
4	Logic analyzer veya osiloskopla upstream SDA/SCL ve bir downstream kanalı izle. Motorlar idle ve hareket halindeyken bak.	Idle’da iki hat da 3.3 V high olmalı; rise time temiz olmalı; step sırasında kısa low glitch veya sürekli low olmamalı.	Sürekli low: short/stuck device. Yavaş rise: pull-up/capacitance. Step ile bozulma: EMI/GND/power.
5	AS5600 diag testi yap: STATUS, AGC, MAGNITUDE, RAW_ANGLE logla ve eklemi yavaşça 360° veya mümkün olan aralıkta çevir.	Sağlıklı: MD=1, ML=0, MH=0, AGC 3.3 V modunda orta değere yakın, raw değer düzgün değişir.	MD=0, ML/MH=1, AGC rail’e yakın veya raw zıplıyorsa manyetik hizalama/mıknatıs/çelik mil problemi vardır. AS5600 AGC 3.3 V modunda 0–128 aralığındadır ve robust performans için ortasına yakın olması istenir.
C) Teensy firmware için somut kod yaması

Bu yama üç şeyi hedefliyor:

Encoder okumayı state-machine haline getirip her slotta sadece tek kanal okumak.
Hatalı kanalı backoff’a almak; aynı arızayı her loop’ta tekrar denememek.
Bus hata durumunda PCA reset + SCL pulse recovery uygulamak.

Wire ile bu hâlâ “tam non-blocking” değildir; tek Wire transaction bloklayabilir. Gerçek hard real-time çözüm, step pulse üretimini main loop’tan bağımsız timer/hardware tabanlı yapmak veya Teensy 4 için non-blocking I2C kullanan bir sürücüye geçmektir. Richard Gemmell’in Teensy4 I2C kütüphanesi master modunda non-blocking API sunduğunu belirtir.

Aşağıdaki kodu mevcut firmware’e I2C/encoder katmanı olarak ekleyip mevcut “her loop’ta 4 encoder oku” bloğunu kaldır.

#include <Arduino.h>
#include <Wire.h>

// İstersen Wire1'e geçebilirsin; o zaman pinleri de değiştir.
// Teensy 4.0: Wire = SDA18/SCL19, Wire1 = SDA17/SCL16 veya 36/37, Wire2 = SDA25/SCL24.
TwoWire& I2C = Wire;

constexpr uint8_t I2C_SDA_PIN = 18;
constexpr uint8_t I2C_SCL_PIN = 19;

constexpr uint8_t PCA_ADDR     = 0x70;
constexpr uint8_t AS5600_ADDR  = 0x36;
constexpr uint8_t ENC_CHANNELS[4] = {1, 2, 4, 6};

constexpr uint32_t I2C_CLOCK_HZ = 100000;

// Bir kanal her 12.5 ms'de okunur => 4 kanalın her biri yaklaşık 20 Hz.
constexpr uint32_t ENC_SLOT_US = 12500;

// Sunum/debug güvenilirliği için true bırak.
// Stabil hale geldikten sonra false yapıp ekstra mux transaction'ını kaldırabilirsin.
constexpr bool ENC_ISOLATE_AFTER_READ = true;

// PCA RESET pinini mutlaka bir Teensy GPIO'ya bağlamanı öneririm.
// Bağlı değilse 255 bırak.
constexpr uint8_t NO_PIN = 255;
constexpr uint8_t PCA_RESET_PIN = NO_PIN;  // örn. 9 yapıp PCA RST'yi D9'a bağla

// Arduino AVR gibi destekleyen core'larda kullanılır; Teensy 4.x'te çoğu kurulumda yoktur.
constexpr uint32_t WIRE_TIMEOUT_US = 3000; // 100 kHz, kısa kablo, AS5600 için pratik başlangıç: 2-5 ms

struct EncoderState {
  uint16_t raw = 0;
  float deg = 0.0f;
  bool ok = false;
  bool stale = true;
  uint8_t err = 0;
  uint16_t failCount = 0;
  uint32_t lastOkMs = 0;
  uint32_t nextTryMs = 0;
  uint32_t lastDurationUs = 0;
};

EncoderState enc[4];

bool encoder_disabled = false;

uint32_t i2c_error_count = 0;
uint32_t i2c_recovery_count = 0;
uint32_t i2c_last_us = 0;
uint32_t i2c_max_us = 0;

static void noteI2cDuration(uint32_t dt) {
  i2c_last_us = dt;
  if (dt > i2c_max_us) i2c_max_us = dt;
}

static void setupI2C() {
  // Önce pinleri input-pullup yapıp idle seviyeyi görebiliriz.
  pinMode(I2C_SDA_PIN, INPUT_PULLUP);
  pinMode(I2C_SCL_PIN, INPUT_PULLUP);
  delay(2);

  if (PCA_RESET_PIN != NO_PIN) {
    digitalWrite(PCA_RESET_PIN, HIGH);
    pinMode(PCA_RESET_PIN, OUTPUT);
  }

  I2C.begin();
  I2C.setClock(I2C_CLOCK_HZ);

#if defined(WIRE_HAS_TIMEOUT)
  I2C.setWireTimeout(WIRE_TIMEOUT_US, true);
  I2C.clearWireTimeoutFlag();
#endif
}

static bool wireTimeoutFlagged() {
#if defined(WIRE_HAS_TIMEOUT)
  bool f = I2C.getWireTimeoutFlag();
  if (f) I2C.clearWireTimeoutFlag();
  return f;
#else
  return false;
#endif
}

static bool i2cPinsLookIdle() {
  // Teensy'de digitalRead genelde pin seviyesini okumak için yeterlidir.
  // Şüphede kalırsan bunu logic analyzer ile doğrula.
  return digitalRead(I2C_SDA_PIN) == HIGH && digitalRead(I2C_SCL_PIN) == HIGH;
}

static void pcaHardwareReset() {
  if (PCA_RESET_PIN == NO_PIN) return;

  digitalWrite(PCA_RESET_PIN, LOW);
  delayMicroseconds(10);   // datasheet minimumu ns mertebesinde; 10 us güvenli marj
  digitalWrite(PCA_RESET_PIN, HIGH);
  delayMicroseconds(10);
}

static bool pcaWriteMaskNoRecover(uint8_t mask) {
  uint32_t t0 = micros();

  I2C.beginTransmission(PCA_ADDR);
  I2C.write(mask);
  uint8_t e = I2C.endTransmission(true);

  uint32_t dt = (uint32_t)(micros() - t0);
  noteI2cDuration(dt);

  if (e != 0 || wireTimeoutFlagged()) {
    i2c_error_count++;
    return false;
  }
  return true;
}

static bool tcaDisableAllNoRecover() {
  return pcaWriteMaskNoRecover(0x00);
}

static bool i2cRecoverBus() {
  static uint32_t lastRecoverMs = 0;
  uint32_t now = millis();

  // Recovery fırtınasını engelle.
  if ((uint32_t)(now - lastRecoverMs) < 20) return false;
  lastRecoverMs = now;

  i2c_recovery_count++;

  // 1) Mux reset: seçili kötü downstream kanalı ayırmanın en temiz yolu.
  pcaHardwareReset();

  // 2) Wire.end() Teensy sürümüne göre sınırlı fayda sağlar; yine de zararsız.
  I2C.end();
  delayMicroseconds(5);

  // 3) SCL pulse recovery: stuck slave SDA'yı bırakırsa bus açılır.
  pinMode(I2C_SDA_PIN, INPUT_PULLUP);
  pinMode(I2C_SCL_PIN, INPUT_PULLUP);
  delayMicroseconds(10);

  for (uint8_t i = 0; i < 9 && digitalRead(I2C_SDA_PIN) == LOW; i++) {
    pinMode(I2C_SCL_PIN, OUTPUT);
    digitalWrite(I2C_SCL_PIN, LOW);
    delayMicroseconds(5);

    pinMode(I2C_SCL_PIN, INPUT_PULLUP); // release high
    delayMicroseconds(5);
  }

  // 4) STOP condition üret: SDA low iken SCL high, sonra SDA release.
  pinMode(I2C_SDA_PIN, OUTPUT);
  digitalWrite(I2C_SDA_PIN, LOW);
  delayMicroseconds(5);

  pinMode(I2C_SCL_PIN, INPUT_PULLUP);
  delayMicroseconds(5);

  pinMode(I2C_SDA_PIN, INPUT_PULLUP);
  delayMicroseconds(10);

  bool released = i2cPinsLookIdle();

  // 5) I2C donanımını tekrar başlat.
  setupI2C();

  // 6) Mux'u tekrar resetle ve tüm kanalları kapatmayı dene.
  pcaHardwareReset();
  if (released) {
    tcaDisableAllNoRecover();
  }

  return released;
}

static bool tcaSelect(uint8_t ch, uint8_t& err) {
  if (ch > 7) {
    err = 100;
    return false;
  }

  // Bus zaten düşük görünüyorsa Wire transaction'a girip uzun blok riski alma.
  if (!i2cPinsLookIdle()) {
    err = 101;
    i2c_error_count++;
    i2cRecoverBus();
    return false;
  }

  if (!pcaWriteMaskNoRecover((uint8_t)(1u << ch))) {
    err = 102;
    i2cRecoverBus();
    return false;
  }

  // Datasheet'e göre STOP sonrası kanal aktif olur.
  // Ek delay şart değil; 2-5 us debug güvenlik marjı olarak bırakılabilir.
  delayMicroseconds(3);
  err = 0;
  return true;
}

static bool as5600ReadBytes(uint8_t muxCh, uint8_t reg, uint8_t* out, uint8_t n, uint8_t& err) {
  if (!tcaSelect(muxCh, err)) return false;

  uint32_t t0 = micros();
  I2C.beginTransmission(AS5600_ADDR);
  I2C.write(reg);
  uint8_t e = I2C.endTransmission(false);   // repeated start
  uint32_t dt = (uint32_t)(micros() - t0);
  noteI2cDuration(dt);

  if (e != 0 || wireTimeoutFlagged()) {
    err = (uint8_t)(110 + e);
    i2c_error_count++;
    i2cRecoverBus();
    return false;
  }

  t0 = micros();
  uint8_t got = I2C.requestFrom(AS5600_ADDR, n, (uint8_t)true);
  dt = (uint32_t)(micros() - t0);
  noteI2cDuration(dt);

  if (got != n || wireTimeoutFlagged()) {
    while (I2C.available()) (void)I2C.read();
    err = 120;
    i2c_error_count++;
    i2cRecoverBus();
    return false;
  }

  for (uint8_t i = 0; i < n; i++) {
    out[i] = (uint8_t)I2C.read();
  }

  if (ENC_ISOLATE_AFTER_READ) {
    // Bu başarısız olursa burada recovery fırtınası başlatmıyoruz;
    // sonraki okuma zaten bus idle kontrolünden geçecek.
    tcaDisableAllNoRecover();
  }

  err = 0;
  return true;
}

static bool as5600Read12(uint8_t muxCh, uint8_t reg, uint16_t& value, uint8_t& err) {
  uint8_t b[2] = {0, 0};
  if (!as5600ReadBytes(muxCh, reg, b, 2, err)) return false;
  value = (uint16_t)(((b[0] & 0x0F) << 8) | b[1]);
  return true;
}

// Mevcut loop'taki 4 encoder for-loop'unun yerine bunu çağır.
static void serviceEncoders() {
  static elapsedMicros slotTimer;
  static uint8_t idx = 0;

  if (encoder_disabled) return;
  if (slotTimer < ENC_SLOT_US) return;
  slotTimer = 0;

  uint8_t i = idx;
  idx = (uint8_t)((idx + 1) & 0x03);

  uint32_t now = millis();
  if ((int32_t)(now - enc[i].nextTryMs) < 0) {
    return; // bu kanal backoff'ta
  }

  uint8_t err = 0;
  uint16_t raw = 0;

  uint32_t t0 = micros();
  bool ok = as5600Read12(ENC_CHANNELS[i], 0x0C, raw, err); // RAW_ANGLE
  uint32_t totalDt = (uint32_t)(micros() - t0);

  enc[i].lastDurationUs = totalDt;

  if (ok) {
    enc[i].raw = raw;
    enc[i].deg = raw * (360.0f / 4096.0f);
    enc[i].ok = true;
    enc[i].stale = false;
    enc[i].err = 0;
    enc[i].failCount = 0;
    enc[i].lastOkMs = now;
    enc[i].nextTryMs = now;
  } else {
    enc[i].ok = false;
    enc[i].err = err;
    enc[i].failCount++;

    uint8_t shift = enc[i].failCount;
    if (shift > 5) shift = 5;

    uint32_t backoffMs = 50UL << shift; // 100, 200, 400, 800, 1600...
    if (backoffMs > 2000) backoffMs = 2000;

    enc[i].nextTryMs = now + backoffMs;

    // Telemetride stale bilgisini ayrıca göster.
    if ((uint32_t)(now - enc[i].lastOkMs) > 500) {
      enc[i].stale = true;
    }
  }
}

// Ana loop iskeleti.
// Kendi firmware'indeki serial parser / telemetry fonksiyonlarına uyarlayın.
void loop() {
  // 1) Her şeyden önce stepper servisleri.
  // for (int j = 0; j < 4; j++) stepper[j].run();

  // 2) Serial komut parser kesinlikle non-blocking olmalı.
  // serviceSerialCommands();

  // 3) Encoder task: her çağrıda en fazla bir kanala dokunur.
  serviceEncoders();

  // 4) Telemetry 20 Hz ile sınırlı olmalı; Serial.print flood yapmamalı.
  // serviceTelemetry20Hz();
}

Bu yamadan sonra telemetriye şu alanları ekle: i2c_last_us, i2c_max_us, i2c_error_count, i2c_recovery_count, her encoder için ok/stale/err/failCount/lastDurationUs. J1 +2° testinde i2c_max_us birkaç ms altında kalıyor ve hareket normale dönüyorsa sorun yazılım mimarisiydi. i2c_max_us hâlâ 20–50 ms görüyorsa kötü kanal/bus elektrik problemi devam ediyor.

Wire.setClock(400000) ancak bus osiloskopta temizse denenmeli. PCA9548A 400 kHz’e kadar, AS5600 ise Fast-mode Plus’a kadar destekler; fakat debug aşamasında 100 kHz daha güvenli.

D) AS5600 manyetik hizalama için AGC / magnitude test kodu

AS5600 register map’te STATUS=0x0B, RAW_ANGLE=0x0C/0x0D, ANGLE=0x0E/0x0F, AGC=0x1A, MAGNITUDE=0x1B/0x1C olarak verilir. RAW_ANGLE unscaled/unmodified değerdir; ANGLE ise scaled değerdir ve 360° sınırında 10-LSB hysteresis içerir. Bu yüzden I2C güvenilirliği açısından 0x0E daha “güvenilir” değildir; full-turn absolute eklem ölçümü için genelde RAW_ANGLE daha temizdir.

Aşağıdaki kod, C bölümündeki as5600ReadBytes() ve as5600Read12() fonksiyonlarını kullanır. Motor hareketi sırasında değil, offline diag modunda çalıştır.

struct AS5600Diag {
  bool ok = false;
  uint8_t err = 0;

  uint8_t status = 0;
  bool md = false; // magnet detected
  bool ml = false; // magnet too weak
  bool mh = false; // magnet too strong

  uint8_t agc = 0;
  uint16_t magnitude = 0;
  uint16_t raw = 0;
  uint16_t angle = 0;
};

static bool as5600Read8(uint8_t muxCh, uint8_t reg, uint8_t& value, uint8_t& err) {
  return as5600ReadBytes(muxCh, reg, &value, 1, err);
}

static bool readAS5600Diag(uint8_t muxCh, AS5600Diag& d) {
  uint8_t err = 0;

  d = AS5600Diag();

  if (!as5600Read8(muxCh, 0x0B, d.status, err)) { d.err = err; return false; }
  if (!as5600Read8(muxCh, 0x1A, d.agc, err))    { d.err = err; return false; }
  if (!as5600Read12(muxCh, 0x1B, d.magnitude, err)) { d.err = err; return false; }
  if (!as5600Read12(muxCh, 0x0C, d.raw, err))       { d.err = err; return false; }
  if (!as5600Read12(muxCh, 0x0E, d.angle, err))     { d.err = err; return false; }

  d.md = (d.status & 0x20) != 0;
  d.ml = (d.status & 0x10) != 0;
  d.mh = (d.status & 0x08) != 0;

  d.ok = true;
  return true;
}

static const char* as5600Verdict(const AS5600Diag& d) {
  if (!d.ok) return "I2C_FAIL";

  if (!d.md) return "NO_MAGNET";
  if (d.mh)  return "TOO_STRONG";
  if (d.ml)  return "TOO_WEAK";

  // 3.3 V modunda AGC datasheet aralığı 0-128.
  // Aşağıdaki eşikler pratik bring-up eşikleridir, datasheet limitleri değildir.
  if (d.agc < 10)  return "AGC_NEAR_MIN_STRONG_OR_CLOSE";
  if (d.agc > 118) return "AGC_NEAR_MAX_WEAK_OR_FAR";
  if (d.agc < 25 || d.agc > 105) return "BORDERLINE_AGC";

  return "OK";
}

static void printAS5600DiagOnce() {
  Serial.println("idx,muxCh,ok,err,raw,raw_deg,angle,status,MD,ML,MH,AGC,magnitude,verdict");

  for (uint8_t i = 0; i < 4; i++) {
    AS5600Diag d;
    bool ok = readAS5600Diag(ENC_CHANNELS[i], d);
    d.ok = ok;

    float rawDeg = d.raw * (360.0f / 4096.0f);

    Serial.print(i);
    Serial.print(',');
    Serial.print(ENC_CHANNELS[i]);
    Serial.print(',');
    Serial.print(d.ok ? 1 : 0);
    Serial.print(',');
    Serial.print(d.err);
    Serial.print(',');
    Serial.print(d.raw);
    Serial.print(',');
    Serial.print(rawDeg, 3);
    Serial.print(',');
    Serial.print(d.angle);
    Serial.print(",0x");
    if (d.status < 16) Serial.print('0');
    Serial.print(d.status, HEX);
    Serial.print(',');
    Serial.print(d.md ? 1 : 0);
    Serial.print(',');
    Serial.print(d.ml ? 1 : 0);
    Serial.print(',');
    Serial.print(d.mh ? 1 : 0);
    Serial.print(',');
    Serial.print(d.agc);
    Serial.print(',');
    Serial.print(d.magnitude);
    Serial.print(',');
    Serial.println(as5600Verdict(d));
  }
}

// Örnek diag loop: motorlar disabled iken 5 Hz log.
static void serviceAS5600DiagMode() {
  static elapsedMillis t;
  if (t < 200) return;
  t = 0;
  printAS5600DiagOnce();
}

Yorumlama:

MD=1, ML=0, MH=0 zorunlu kabul edilmeli. Datasheet’e göre MD magnet detected, ML magnet too weak, MH magnet too strong anlamına gelir.
3.3 V modunda AGC aralığı 0–128; hedef yaklaşık orta bölge, yani 64 civarıdır. AGC≈0 çok güçlü/çok yakın, AGC≈128 çok zayıf/çok uzak gibi düşünülmeli.
MAGNITUDE için datasheet evrensel “şu count sağlıklıdır” sınırı vermez; internal CORDIC magnitude değeridir. Bu yüzden magnitude’u kanal karşılaştırması, rotasyon boyunca dalgalanma ve mekanik hizalama trendi için kullan. Büyük periyodik dalgalanma, mıknatısın eksenden kaçık/tiltli veya çelik çevresinin alanı bozduğunu gösterir.
Datasheet manyetik alan için Bz’nin 30–90 mT aralığında olmasını, magnet detection seviyesinin 8 mT olduğunu verir.
E) Encoder devre dışı kalırsa açık çevrim güvenli kullanım kuralları

Açık çevrimde AccelStepper yalnızca “nerede olduğunu düşündüğünü” bilir; motor stall olursa gerçek pozisyonu bilemez. Bu caveat kütüphane dokümanında açıkça belirtilir.

Minimum güvenlik kuralları:

Başlangıç pozu kesin tanımlı olsun. Encoder kapalıysa her power-up sonrası ya limit switch/homing yapılmalı ya da kol fiziksel olarak bilinen “home fixture” pozuna getirilmeden motor enable edilmemeli.
Soft limit şart. Her joint için min_deg/max_deg, min_steps/max_steps clamp et. Komut parser, limit dışı hedefi reddetsin; sadece hedefi kırpıp sessizce uygulamasın.
Küçük incremental move sınırı koy. Sunum modunda tek komutta örneğin J1/J4 için 2–5°, J2/J3 için daha düşük limit uygula. Büyük hareketler çok parçalı ve yavaş planlansın.
Hız/ivme düşük kalsın. Encoder kapalı modda hız, ivme ve jerk değerlerini normal modun altına indir. Özellikle gearbox’lı NEMA17’de kaçırılan step pozisyon hatası olarak birikir.
Hareket zaman aşımı koy. Hedefe gitmesi beklenen sürenin örneğin 1.5–2 katı geçilirse tüm eksenleri stop/disable et. Step counter hedefe ulaşmış görünse bile fiziksel sıkışmayı tespit edemeyeceğini varsay.
E-stop ve enable kill gerçek hardware olsun. Yazılım stop dışında TMC enable hattını veya motor power enable hattını kesen fiziksel acil stop bulunmalı.
Komut watchdog’u kullan. PC’den belirli süre geçerli komut/heartbeat gelmezse yeni hareket kabul etme ve motorları kontrollü durdur.
Reset sonrası motorları otomatik hareket ettirme. Brownout, USB reconnect veya Teensy reset sonrası pozisyon state’i invalid kabul edilmeli; homing/manual confirm olmadan move_deg reddedilmeli.
Self-collision ve workspace limitleri yazılımda olsun. Sadece joint limit yetmez; kolun kendi parçalarına, masaya ve kablolara çarpmasını engelleyen basit forbidden-zone kontrolleri koy.
I2C diag/scan hareket sırasında yasak olsun. scan_i2c, printAS5600Diag, uzun telemetry dump gibi işlemler yalnızca all_motors_idle == true iken çalışsın.
Sunum modu için fail policy net olsun. Encoder stale veya enc_ok=false olursa üç moddan birini seç: tamamen stop, encoder okumayı devre dışı bırakıp düşük hızlı açık çevrim, veya sadece mevcut hareketi bitirip yeni komut reddet. En güvenlisi: yeni hareket reddetmek ve kullanıcıdan enc_disable + open_loop_ack gibi bilinçli onay istemek.

Bu sistemde en hızlı güvenilir kazanım: PCA RESET pinini Teensy’ye bağla, gerçek pull-up/decoupling’i doğrula, encoder okumayı state-machine + backoff’a geçir, scan_i2c’yi hareket sırasında kilitle ve telemetride I2C sürelerini görünür yap.

---

# BİZİM AKSİYON NOTLARI (Claude tarafından doldurulan)

## A) Kök neden değerlendirmesi (özet)

**Birincil — yazılım mimarisi (en olası):**
- Encoder okuma main loop içinde **senkron + bloklayıcı**. `Wire.endTransmission(false)` ve `requestFrom()` hata durumunda 10-50 ms+ bloklayabilir.
- AccelStepper `.run()` her step için ayrı çağrılmalı. I2C bloku bu çağrıyı starve edip motor donmasına sebep oluyor. (Bizim `enc_disable on=1` sonrası motorun düzelmesi tam bunu doğruluyor.)
- Hata yolunda **backoff yok** — kötü kanal her loop'ta tekrar deniyor, sürekli timeout.
- Teensy 4.x'te `setWireTimeout()` API'sı güvenilmez.

**İkincil — donanım/elektrik:**
- Teensy 4.0 dahili pull-up çok zayıf → 1k-4.7k harici pull-up gerek.
- **PCA9548A RESET pini bağlı değil** → bus hang recovery imkansız.
- Stepper motor faz kabloları SDA/SCL'ye yakınsa noise/EMI sızar.
- AS5600 yanlarında 100nF decoupling şart.

**Üçüncül — manyetik mount:**
- Çelik mil manyetik alanı bozabilir AMA bu I2C'yi kilitlemez, sadece açı değerini bozar.
- AGC/MD/MH register'larından teşhis edilebilir.

## B) Önerilen teşhis adımları (sırayla)

1. **Firmware'e timing sayaçları ekle** ve telemetri'ye yaz: `i2c_last_us`, `i2c_max_us`, `i2c_error_count`, `i2c_recovery_count`, her encoder için `failCount`, `lastDurationUs`. Sağlıklı: tek okuma <2 ms. 10-50 ms+ görürsen tanı kesinleşir.

2. **PCA'yı bypass et**: Tek AS5600'ü direkt Teensy Wire pinlerine kısa kabloyla bağla. Sağlıklı çalışırsa → PCA/kanal/kablo. Hala kilitleniyorsa → modül/pull-up/güç/Teensy I2C.

3. **PCA ile her kanalı tek tek izole**: Sadece kanal 1, sonra 2, 4, 6 — kötü kanal/modül izolasyonu.

4. **Logic analyzer / osiloskop** ile SDA/SCL trace: idle 3.3V, rise time temiz olmalı. Motor hareket ederken bozulma → EMI/GND.

5. **AS5600 diag** (STATUS/AGC/MAGNITUDE/RAW_ANGLE): Eklem 360° döndürülürken logla. MD=1, ML=0, MH=0, AGC ~64 (orta) sağlıklı.

## C) Uygulanacak kod/kablolama değişiklikleri

**Firmware (SUNUM SONRASI — yarın için fazla riskli):**

1. **State-machine encoder okuma**: Her loop'ta SADECE 1 kanal, `ENC_SLOT_US=12500` (12.5 ms slot, 4 kanal ~20 Hz). `elapsedMicros` ile zaman kapısı.
2. **Exponential backoff**: Hatalı kanala `50 << failCount` ms (50→100→200→400→800→1600→2000 cap).
3. **Bus recovery rutini** (`i2cRecoverBus()`):
   - PCA hardware reset (RESET pini LOW→HIGH)
   - `Wire.end()` + 5 us
   - SCL pulse recovery (9 puls)
   - STOP condition
   - `setupI2C()` + `tcaDisableAll`
4. **Pin idle kontrolü**: Wire transaction'a girmeden önce SDA/SCL HIGH mı bak. Düşükse direkt recovery, Wire'a girip bloklanma.
5. **`ENC_ISOLATE_AFTER_READ`**: Başarılı okuma sonrası `tcaDisableAll()`.
6. **`WIRE_HAS_TIMEOUT` koruma** (varsa): `setWireTimeout(3000, true)`.
7. **Telemetri zenginleştir**: Yukarıdaki sayaçları JSON'a ekle.
8. **`scan_i2c` hareket sırasında lock**: `all_motors_idle` değilse reddet.

**Kablolama (SUNUM ÖNCESİ yapılabilir — kısa iş):**

1. **PCA9548A RESET pinini Teensy GPIO'ya bağla** (örn. D9). Recovery'nin ön şartı.
2. Her AS5600 yanına **100 nF decoupling** (VCC-GND arası).
3. Upstream **4.7k veya 2.2k harici pull-up** doğrula.
4. Motor faz kabloları SDA/SCL'den **fiziksel olarak ayrı** (tercihen örgülü).
5. Sinyal GND ile motor GND **star ground** noktasında birleşsin.

## D) Açık çevrim güvenlik önerileri (encoder olmadan sunum için)

GPT'nin 11 maddesi → bizdeki duruma uyarlama:

| # | Madde | Bizdeki durum |
|---|---|---|
| 1 | Başlangıç pozu kesin | Manuel park hizalama — yeterli |
| 2 | Soft limit clamp + REDDET | Conservative yazıldı, bridge reddeder ✅ |
| 3 | Komut başına küçük delta | Bridge'de var (0.3-0.5°/tick) ✅ |
| 4 | Düşük hız/ivme | J1/J4 8°/s, J2/J3 5-6°/s ✅ |
| 5 | Hareket timeout | YOK — eklenmeli (sunum sonrası) |
| 6 | Hardware e-stop | Xbox B (yazılım); fiziksel buton YOK ⚠ |
| 7 | Command watchdog (heartbeat) | Firmware'de `last_cmd_ms` var, kullanım kontrol et |
| 8 | Reset sonrası otomatik hareket etme | Boot'ta park kabul, OK ✅ |
| 9 | Self-collision / workspace check | KAPALI (user istek) — risk ⚠ |
| 10 | `scan_i2c` hareket sırasında yasak | Şu an kontrolsüz, eklenecek |
| 11 | Encoder stale fail policy | Encoder zaten kapalı, mevcut durumda gerekmez |

**Sunum için kritik:**
- Xbox **deadman A button** (var) — basılı tutmazsa komut geçmez
- Hardware e-stop yoksa, sunumda **USB çekme = acil duruş** prosedürü
- Sunum başında **limit testi**: J1'i +40°'ye götür, +41° komutu reddedilmeli (canlı doğrulama)

---

## Sonuç / karar

**Sunum öncesi (bugün/yarın sabah) — RİSKSİZ:**
- Firmware'e dokunma. State-machine yaması güzel ama bring-up/debug zaman alır.
- Conservative limit + bridge stall detection + Xbox deadman ile sunumu yap.
- Opsiyonel: PCA RESET pini bağlama (kablolama 5dk iş), ama yamayı sunum sonrası uygula.

**Sunum sonrası — uygulama sırası:**
1. PCA RESET pinini Teensy GPIO'ya bağla
2. Her AS5600 yanına 100 nF
3. State-machine + backoff + recovery firmware yamasını uygula (`serviceEncoders()`)
4. Telemetri sayaçlarını ekle, J1 +2° testi ile `i2c_max_us` ölç
5. Sağlıklıysa encoder watchdog'u aç (Katman 4 aktif)
6. AS5600 diag (AGC/MD/MH) — mıknatıs hizalama doğrula

**Karar:** Sunum stratejisi → **sim demo + açık çevrim canlı robot (küçük hareket)**. Encoder düzeltmesi → sunum sonrası iş.