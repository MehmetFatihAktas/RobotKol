// RobotKOL_Teensy.ino
// Teensy 4.0 firmware
// Rol: PC host tarafindan USB-Serial JSON komutlari al, gercek zamanli
// motor/servo kontrolu yap, AS5600 encoder snapshot ve telemetri gonder.
//
// Kutuphaneler:
//   AccelStepper  - step motor hiz/ivme profili
//   TMCStepper    - TMC2209 UART konfiguruasyonu (akim, mikrostep)
//   PWMServo      - Teensy icin servo PWM
//   Wire          - PCA9548A + AS5600
//
// Not: Guncel mimaride ToF sensoru ve CSI kamera aktif bilesen degildir.
// Protokol: 03_pc_host_teensy_protokol.md

#include <Arduino.h>
#include <AccelStepper.h>
#include <TMCStepper.h>
#include <PWMServo.h>
#include <Wire.h>
#include <ArduinoJson.h>

// ---------- Pin haritası (02_pin_map.md ile birebir) ----------
constexpr uint8_t M1_STEP = 2,  M1_DIR = 3;
constexpr uint8_t M2_STEP = 4,  M2_DIR = 5;
constexpr uint8_t M3_STEP = 6,  M3_DIR = 9;
constexpr uint8_t M4_STEP = 10, M4_DIR = 11;
constexpr uint8_t EN_PIN  = 12;          // ortak, aktif-düşük

constexpr uint8_t SERVO1_PIN = 14;       // SWAP 2026-06-09: kullanicinin servosu pin 14'te
constexpr uint8_t SERVO2_PIN = 15;       // SWAP: eski S1 pin'i. Su an bos / kullanilmiyor.
constexpr bool SERVO1_ENABLED = true;
constexpr bool SERVO2_ENABLED = false;   // S2 hala disable: pin 15 bos.

// Optional battery monitor. Keep disabled until a real voltage divider is wired
// from VMOT/battery+ to A0. Default divider ratio 11.0 matches 100k/10k.
constexpr uint8_t BATTERY_ADC_PIN = A0;
constexpr float BATTERY_ADC_REF_V = 3.3f;
constexpr float BATTERY_DIVIDER_RATIO_DEFAULT = 11.0f;
constexpr float BATTERY_WARN_V_DEFAULT = 10.8f;
constexpr float BATTERY_CRITICAL_V_DEFAULT = 10.2f;
constexpr float BATTERY_SHUTDOWN_V_DEFAULT = 10.0f;

constexpr float PARK_DEG[4] = {
  0.0f,  // J1
  0.0f,  // J2
  0.0f,  // J3
  0.0f,  // J4
};

constexpr uint8_t PCA_ADDR   = 0x70;
constexpr uint8_t AS5600_ADDR = 0x36;
constexpr uint8_t ENC_CHANNELS[4] = {1, 2, 4, 6};  // fiziksel PCA kanallari, araliklar lehim boslugu icin bilerek birakildi

// TMC2209 UART
#define TMC_SERIAL Serial2
constexpr float R_SENSE = 0.11f;         // tipik breakout (modele göre değişir)
constexpr uint8_t TMC_ADDR[4] = {0b00, 0b01, 0b10, 0b11};

// --- Motor: Usongshine 17HS4401 + 2-stage compound planetary ---
//   Motor: 1.7A pik, 40 N·cm tutma, 200 step/tur
//   Gearbox: 28.4:1 (3D baskı) → eklem başı ~7.4 N·m gerçek tork
constexpr uint16_t MOTOR_STEPS_PER_REV = 200;
constexpr uint16_t MICROSTEPS = 16;
constexpr float    GEAR_RATIO = 28.4f;

// Microstep / eklem derecesi
//   200 × 16 × 28.4 / 360 = 252.44
constexpr float STEPS_PER_DEG =
    (MOTOR_STEPS_PER_REV * MICROSTEPS * GEAR_RATIO) / 360.0f;

// Derece <-> step dönüşüm yardımcıları
inline int32_t degToSteps(float deg)   { return (int32_t)(deg * STEPS_PER_DEG); }
inline float   stepsToDeg(int32_t stp) { return stp / STEPS_PER_DEG; }

// Eksen başına akım (mA RMS) — gearbox sayesinde düşük tutuldu
// Motor: 17HS4401, 1.7A pik (~1.2A RMS sınırı). Düşük akımdan başlandı, J3/J4
// dönmeyince yükseltildi. Runtime'da {"cmd":"set_current","j":[..]} ile ayarlanabilir.
constexpr uint16_t RMS_CURRENT[4] = {
  1200,   // J1 taban
  1350,   // J2 omuz
  1500,   // J3 dirsek
  1400,   // J4 on kol
};

// Eksen başına hız/ivme (microstep/s, microstep/s^2)
// Yanındaki yorum eklem çıkışındaki hızın derece eşdeğeri
constexpr float MAX_SPEED[4] = {
  15000,  // J1 ~60 °/s
  10000,  // J2 ~40 °/s
  12000,  // J3 ~48 °/s
  18000,  // J4 ~72 °/s
};
constexpr float MAX_ACCEL[4] = {
  20000,  // J1
  15000,  // J2
  18000,  // J3
  24000,  // J4
};

// ---------- Global nesneler ----------
AccelStepper stepper[4] = {
  AccelStepper(AccelStepper::DRIVER, M1_STEP, M1_DIR),
  AccelStepper(AccelStepper::DRIVER, M2_STEP, M2_DIR),
  AccelStepper(AccelStepper::DRIVER, M3_STEP, M3_DIR),
  AccelStepper(AccelStepper::DRIVER, M4_STEP, M4_DIR),
};

TMC2209Stepper tmc[4] = {
  TMC2209Stepper(&TMC_SERIAL, R_SENSE, TMC_ADDR[0]),
  TMC2209Stepper(&TMC_SERIAL, R_SENSE, TMC_ADDR[1]),
  TMC2209Stepper(&TMC_SERIAL, R_SENSE, TMC_ADDR[2]),
  TMC2209Stepper(&TMC_SERIAL, R_SENSE, TMC_ADDR[3]),
};

PWMServo servo1, servo2;
int servo_target_deg[2]  = {90, 90};
int servo_current_deg[2] = {90, 90};   // Smooth-motion için anlık konum
bool servo_attached[2]   = {false, false};

// Servo komut clamp aralıkları — mekanik kabloluk / bracket sınırları.
// PC host'tan gelen değerler bu aralıkta SAĞLAMA alınır; mekanik zorlama olmaz.
constexpr int SERVO1_MIN = 75;
constexpr int SERVO1_MAX = 105;
constexpr int SERVO2_MIN = 80;
constexpr int SERVO2_MAX = 100;

// Smooth motion — servoyu hedefe ANINDA değil, kademe kademe gönderir. Anî
// adım sesi/kırılma kaybolur. STEP_MS başına 1° hareket eder.
//   STEP_MS = 15  →  ~67°/sn  (orta hız, agresif test)
//   STEP_MS = 25  →  ~40°/sn  (yumuşak, normal)
//   STEP_MS = 50  →  ~20°/sn  (çok yumuşak, ilk bring-up)
constexpr uint32_t SERVO_STEP_MS = 75;  // 1 deg / 75 ms ~= 13 deg/s for slow autonomous tray roll.
uint32_t last_servo_step_ms = 0;

// ---------- Durum ----------
struct JointState {
  int32_t target_steps = 0;
  uint16_t encoder_raw = 0;     // 0..4095
  float    encoder_deg = 0.0f;
};
JointState joint[4];

bool     motors_enabled = false;
bool     encoder_disabled = true;    // BOOT-ONCE strateji: setup()'ta tek okuma, loop'ta KAPALI (I2C lockup engellenir)
uint32_t last_tlm_ms = 0;
uint32_t last_cmd_ms = 0;
constexpr uint32_t TLM_PERIOD_MS = 50;  // 20 Hz telemetri
constexpr uint32_t CMD_TIMEOUT_MS = 500;  // PC host/Xbox baglantisi koparsa hareketi durdur, motorlari tut
bool command_timeout_latched = false;

bool battery_sense_enabled = false;
bool battery_auto_park_enabled = false;
bool battery_low_latched = false;
float battery_divider_ratio = BATTERY_DIVIDER_RATIO_DEFAULT;
float battery_warn_v = BATTERY_WARN_V_DEFAULT;
float battery_critical_v = BATTERY_CRITICAL_V_DEFAULT;
float battery_shutdown_v = BATTERY_SHUTDOWN_V_DEFAULT;
float battery_voltage_v = NAN;
uint16_t battery_raw_adc = 0;

bool park_requested_by_battery = false;

void idleServoPin(uint8_t pin) {
  analogWrite(pin, 0);
  pinMode(pin, OUTPUT);
  digitalWrite(pin, LOW);
}

bool servoEnabledByIndex(uint8_t idx) {
  if (idx == 0) return SERVO1_ENABLED;
  if (idx == 1) return SERVO2_ENABLED;
  return false;
}

void attachServoByIndex(uint8_t idx) {
  if (!servoEnabledByIndex(idx)) {
    detachServoByIndex(idx);
    return;
  }
  // Attach edildiğinde servo'yu ANLIK olarak son bilinen current'a koy.
  // Hedef farklıysa loop'taki servoSmoothStep target'a doğru her tick 1°
  // ilerleyecek; servo aniden 90°'lik bir sıçrama yapmaz.
  if (idx == 0 && !servo_attached[0]) {
    servo_attached[0] = servo1.attach(SERVO1_PIN);
    servo1.write(servo_current_deg[0]);
  } else if (idx == 1 && !servo_attached[1]) {
    servo_attached[1] = servo2.attach(SERVO2_PIN);
    servo2.write(servo_current_deg[1]);
  }
}

void detachServoByIndex(uint8_t idx) {
  if (idx == 0) {
    servo_attached[0] = false;
    idleServoPin(SERVO1_PIN);
  } else if (idx == 1) {
    servo_attached[1] = false;
    idleServoPin(SERVO2_PIN);
  }
}

void detachOtherServo(uint8_t idx) {
  if (idx != 0) detachServoByIndex(0);
  if (idx != 1) detachServoByIndex(1);
}

// Hedefi SET et — gerçek PWM yazımı servoSmoothStep tarafından kademeli yapılır.
void writeServoTarget(uint8_t idx, int deg) {
  if (!servoEnabledByIndex(idx)) {
    if (idx == 0) {
      servo_target_deg[0] = 90;
      servo_current_deg[0] = 90;
    } else if (idx == 1) {
      servo_target_deg[1] = 90;
      servo_current_deg[1] = 90;
    }
    detachServoByIndex(idx);
    return;
  }
  if (idx == 0) {
    servo_target_deg[0] = constrain(deg, SERVO1_MIN, SERVO1_MAX);
    attachServoByIndex(0);
  } else if (idx == 1) {
    servo_target_deg[1] = constrain(deg, SERVO2_MIN, SERVO2_MAX);
    attachServoByIndex(1);
  }
}

void writeServoTargetDirect(uint8_t idx, int deg) {
  detachOtherServo(idx);
  writeServoTarget(idx, deg);
}

// Loop'tan çağrılır — her SERVO_STEP_MS'de 1° hareket eder. Smooth motion
// servonun mekanik kasaya tokuşmasını ve "sert hareket" sesini engeller.
void servoSmoothStep() {
  uint32_t now = millis();
  if (now - last_servo_step_ms < SERVO_STEP_MS) return;
  last_servo_step_ms = now;

  for (int i = 0; i < 2; i++) {
    if (!servoEnabledByIndex((uint8_t)i)) {
      detachServoByIndex((uint8_t)i);
      continue;
    }
    if (!servo_attached[i]) continue;
    if (servo_current_deg[i] == servo_target_deg[i]) continue;

    int delta = servo_target_deg[i] - servo_current_deg[i];
    servo_current_deg[i] += (delta > 0) ? 1 : -1;

    if (i == 0) servo1.write(servo_current_deg[i]);
    else        servo2.write(servo_current_deg[i]);
  }
}

void sendServoStatus(const char* msg = "servo_status") {
  StaticJsonDocument<320> d;
  d["ack"] = true;
  d["msg"] = msg;
  JsonArray pin = d.createNestedArray("pin");
  JsonArray target = d.createNestedArray("target_deg");
  JsonArray current = d.createNestedArray("current_deg");
  JsonArray attached = d.createNestedArray("attached");
  JsonArray enabled = d.createNestedArray("enabled");
  pin.add(SERVO1_PIN);
  pin.add(SERVO2_PIN);
  target.add(servo_target_deg[0]);
  target.add(servo_target_deg[1]);
  current.add(servo_current_deg[0]);
  current.add(servo_current_deg[1]);
  attached.add(servo_attached[0]);
  attached.add(servo_attached[1]);
  enabled.add(SERVO1_ENABLED);
  enabled.add(SERVO2_ENABLED);
  serializeJson(d, Serial);
  Serial.println();
}

// ---------- I2C mux ----------
inline void tcaSelect(uint8_t ch) {
  Wire.beginTransmission(PCA_ADDR);
  Wire.write(1 << ch);
  Wire.endTransmission();
}

inline void tcaDisableAll() {
  Wire.beginTransmission(PCA_ADDR);
  Wire.write(0);
  Wire.endTransmission();
}

bool i2cProbe(uint8_t addr) {
  for (int attempt = 0; attempt < 3; attempt++) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) return true;
    delay(2);
  }
  return false;
}

// AS5600 ham açı okuma (0..4095)
bool as5600Read(uint8_t ch, uint16_t& raw_out) {
  tcaSelect(ch);
  delayMicroseconds(500);
  Wire.beginTransmission(AS5600_ADDR);
  Wire.write(0x0C);                       // RAW ANGLE H
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(AS5600_ADDR, (uint8_t)2) != 2) return false;
  uint16_t hi = Wire.read();
  uint16_t lo = Wire.read();
  raw_out = ((hi & 0x0F) << 8) | lo;
  return true;
}

bool as5600ReadByte(uint8_t ch, uint8_t reg, uint8_t& value_out) {
  tcaSelect(ch);
  delayMicroseconds(500);
  Wire.beginTransmission(AS5600_ADDR);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(AS5600_ADDR, (uint8_t)1) != 1) return false;
  value_out = Wire.read();
  return true;
}

bool as5600ReadWord(uint8_t ch, uint8_t reg, uint16_t& value_out) {
  tcaSelect(ch);
  delayMicroseconds(500);
  Wire.beginTransmission(AS5600_ADDR);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(AS5600_ADDR, (uint8_t)2) != 2) return false;
  uint16_t hi = Wire.read();
  uint16_t lo = Wire.read();
  value_out = ((hi & 0x0F) << 8) | lo;
  return true;
}

void setMotorsEnabled(bool on) {
  motors_enabled = on;
  digitalWrite(EN_PIN, motors_enabled ? LOW : HIGH);  // aktif-dusuk
}

bool anyJointMoving() {
  for (int i = 0; i < 4; i++) {
    if (stepper[i].distanceToGo() != 0) return true;
  }
  return false;
}

void moveToParkPose(float vdeg = 4.0f, float adeg = 8.0f) {
  for (int i = 0; i < 4; i++) {
    int32_t s = degToSteps(PARK_DEG[i]);
    stepper[i].setMaxSpeed(vdeg * STEPS_PER_DEG);
    stepper[i].setAcceleration(adeg * STEPS_PER_DEG);
    stepper[i].moveTo(s);
    joint[i].target_steps = s;
  }
}

bool isParked() {
  for (int i = 0; i < 4; i++) {
    if (labs(stepper[i].currentPosition() - degToSteps(PARK_DEG[i])) > degToSteps(0.5f)) {
      return false;
    }
  }
  return true;
}

void updateBatteryVoltage() {
  if (!battery_sense_enabled) {
    battery_voltage_v = NAN;
    battery_raw_adc = 0;
    return;
  }

  battery_raw_adc = analogRead(BATTERY_ADC_PIN);
  float adc_v = (battery_raw_adc / 4095.0f) * BATTERY_ADC_REF_V;
  float measured_v = adc_v * battery_divider_ratio;
  if (isnan(battery_voltage_v)) {
    battery_voltage_v = measured_v;
  } else {
    battery_voltage_v = 0.85f * battery_voltage_v + 0.15f * measured_v;
  }

  if (battery_voltage_v <= battery_critical_v) {
    battery_low_latched = true;
    if (battery_auto_park_enabled && !park_requested_by_battery) {
      park_requested_by_battery = true;
      setMotorsEnabled(true);
      moveToParkPose(3.0f, 6.0f);
    }
  }

  if (battery_voltage_v <= battery_shutdown_v) {
    for (int i = 0; i < 4; i++) stepper[i].stop();
    setMotorsEnabled(false);
  }
}

void sendI2CScan() {
  StaticJsonDocument<512> d;
  d["ack"] = true;
  d["msg"] = "scan_i2c";
  JsonArray seen = d.createNestedArray("seen");
  for (uint8_t addr = 1; addr < 127; addr++) {
    if (i2cProbe(addr)) seen.add(addr);
  }

  d["pca"] = false;
  for (JsonVariant v : seen) {
    if ((uint8_t)v.as<int>() == PCA_ADDR) {
      d["pca"] = true;
      break;
    }
  }

  JsonArray ch = d.createNestedArray("channels");
  JsonArray enc = d.createNestedArray("enc");
  for (int i = 0; i < 4; i++) {
    ch.add(ENC_CHANNELS[i]);
    uint16_t raw = 0;
    enc.add(as5600Read(ENC_CHANNELS[i], raw));
  }
  tcaDisableAll();
  serializeJson(d, Serial);
  Serial.println();
}

void sendDiag() {
  StaticJsonDocument<1024> d;
  d["ack"] = true;
  d["msg"] = "diag";
  d["t"] = millis();
  d["en"] = motors_enabled;
  d["cmd_age_ms"] = millis() - last_cmd_ms;
  JsonArray ch = d.createNestedArray("channels");
  JsonArray ok = d.createNestedArray("enc_ok");
  JsonArray raw = d.createNestedArray("enc_raw");
  JsonArray deg = d.createNestedArray("enc_deg");
  JsonArray agc = d.createNestedArray("enc_agc");
  JsonArray mag = d.createNestedArray("enc_mag");
  JsonArray md = d.createNestedArray("status_md");
  JsonArray ml = d.createNestedArray("status_ml");
  JsonArray mh = d.createNestedArray("status_mh");

  for (int i = 0; i < 4; i++) {
    const uint8_t channel = ENC_CHANNELS[i];
    ch.add(channel);

    uint16_t raw_angle = 0;
    uint8_t status = 0;
    uint8_t agc_value = 0;
    uint16_t magnitude = 0;

    const bool raw_ok = as5600Read(channel, raw_angle);
    const bool status_ok = as5600ReadByte(channel, 0x0B, status);
    const bool agc_ok = as5600ReadByte(channel, 0x1A, agc_value);
    const bool mag_ok = as5600ReadWord(channel, 0x1B, magnitude);
    const bool all_ok = raw_ok && status_ok && agc_ok && mag_ok;

    ok.add(all_ok);
    raw.add(raw_ok ? raw_angle : 0);
    deg.add(raw_ok ? raw_angle * (360.0f / 4096.0f) : 0.0f);
    agc.add(agc_ok ? agc_value : 0);
    mag.add(mag_ok ? magnitude : 0);
    md.add(status_ok ? ((status & 0x20) != 0) : false);
    ml.add(status_ok ? ((status & 0x10) != 0) : false);
    mh.add(status_ok ? ((status & 0x08) != 0) : false);
  }

  tcaDisableAll();
  serializeJson(d, Serial);
  Serial.println();
}

// ---------- Komut ayrıştırma (satır bazlı JSON) ----------
// Örn: {"cmd":"move","j":[1000,-500,0,0],"v":800,"a":1600}\n
//      {"cmd":"servo","s":[90,45]}\n
//      {"cmd":"en","on":1}\n
//      {"cmd":"home"}\n

constexpr size_t JSON_BUF = 512;
StaticJsonDocument<JSON_BUF> doc;
String lineBuf;

void sendAck(const char* msg, bool ok = true) {
  StaticJsonDocument<128> d;
  d["ack"] = ok;
  d["msg"] = msg;
  serializeJson(d, Serial);
  Serial.println();
}

void sendEncoderSnapshot() {
  StaticJsonDocument<512> d;
  d["ack"] = true;
  d["msg"] = "enc_snapshot";
  d["t"] = millis();
  JsonArray ok = d.createNestedArray("ok");
  JsonArray raw = d.createNestedArray("enc_raw");
  JsonArray deg = d.createNestedArray("enc_deg");

  for (int i = 0; i < 4; i++) {
    uint16_t value = 0;
    bool read_ok = as5600Read(ENC_CHANNELS[i], value);
    ok.add(read_ok);
    raw.add(read_ok ? value : 0);
    float angle = read_ok ? value * (360.0f / 4096.0f) : joint[i].encoder_deg;
    deg.add(angle);
    if (read_ok) {
      joint[i].encoder_raw = value;
      joint[i].encoder_deg = angle;
    }
  }

  tcaDisableAll();
  serializeJson(d, Serial);
  Serial.println();
}

void sendEncoderChannelScan() {
  StaticJsonDocument<768> d;
  d["ack"] = true;
  d["msg"] = "enc_scan";
  d["t"] = millis();
  JsonArray channels = d.createNestedArray("channels");
  JsonArray present = d.createNestedArray("present");
  JsonArray raw = d.createNestedArray("enc_raw");
  JsonArray deg = d.createNestedArray("enc_deg");

  for (uint8_t ch = 0; ch < 8; ch++) {
    uint16_t value = 0;
    bool ok = as5600Read(ch, value);
    channels.add(ch);
    present.add(ok);
    raw.add(ok ? value : 0);
    deg.add(ok ? value * (360.0f / 4096.0f) : 0.0f);
  }

  tcaDisableAll();
  serializeJson(d, Serial);
  Serial.println();
}

void sendTelemetry() {
  StaticJsonDocument<1024> d;
  d["t"] = millis();
  JsonArray enc = d.createNestedArray("enc_deg");     // AS5600 ölçümü
  JsonArray pos = d.createNestedArray("pos_steps");   // stepper hedef step
  JsonArray jdeg = d.createNestedArray("joint_deg");  // stepper pozisyonu derece
  JsonArray target = d.createNestedArray("target_deg");
  for (int i = 0; i < 4; i++) {
    enc.add(joint[i].encoder_deg);
    long cur = stepper[i].currentPosition();
    pos.add(cur);
    jdeg.add(stepsToDeg(cur));
    target.add(stepsToDeg(joint[i].target_steps));
  }
  d["en"]     = motors_enabled;
  d["moving"] = anyJointMoving();
  d["parked"] = isParked();
  d["cmd_age_ms"] = millis() - last_cmd_ms;
  d["battery_sensor"] = battery_sense_enabled;
  d["battery_auto_park"] = battery_auto_park_enabled;
  if (battery_sense_enabled && !isnan(battery_voltage_v)) {
    d["battery_v"] = battery_voltage_v;
    d["battery_raw"] = battery_raw_adc;
    d["battery_warning"] = battery_voltage_v <= battery_warn_v;
    d["battery_critical"] = battery_voltage_v <= battery_critical_v;
    d["battery_shutdown"] = battery_voltage_v <= battery_shutdown_v;
  } else {
    d["battery_v"] = nullptr;
    d["battery_raw"] = 0;
    d["battery_warning"] = false;
    d["battery_critical"] = false;
    d["battery_shutdown"] = false;
  }
  d["battery_low_latched"] = battery_low_latched;
  d["park_requested"] = park_requested_by_battery;
  JsonArray sdeg = d.createNestedArray("servo_deg");
  JsonArray satt = d.createNestedArray("servo_attached");
  sdeg.add(servo_target_deg[0]);
  sdeg.add(servo_target_deg[1]);
  satt.add(servo_attached[0]);
  satt.add(servo_attached[1]);
  serializeJson(d, Serial);
  Serial.println();
}

void handleCommand(JsonDocument& d) {
  const char* cmd = d["cmd"] | "";
  last_cmd_ms = millis();
  command_timeout_latched = false;
  if (strcmp(cmd, "move") == 0) {
    // Step cinsinden mutlak pozisyon
    JsonArray j = d["j"].as<JsonArray>();
    float v = d["v"] | 800.0f;
    float a = d["a"] | 1600.0f;
    for (int i = 0; i < 4 && i < (int)j.size(); i++) {
      stepper[i].setMaxSpeed(v);
      stepper[i].setAcceleration(a);
      stepper[i].moveTo((long)j[i]);
      joint[i].target_steps = (int32_t)j[i];
    }
    sendAck("move");
  } else if (strcmp(cmd, "move_deg") == 0) {
    // Derece cinsinden mutlak eklem açısı
    JsonArray j = d["j"].as<JsonArray>();
    for (int i = 0; i < 4 && i < (int)j.size(); i++) {
      int32_t s = degToSteps((float)j[i]);
      // Hız/ivme derece/s veriliyorsa step/s'ye çevir
      float vdeg = d["v"] | 0.0f;
      float adeg = d["a"] | 0.0f;
      if (vdeg > 0) stepper[i].setMaxSpeed(vdeg * STEPS_PER_DEG);
      if (adeg > 0) stepper[i].setAcceleration(adeg * STEPS_PER_DEG);
      stepper[i].moveTo(s);
      joint[i].target_steps = s;
    }
    sendAck("move_deg");
  } else if (strcmp(cmd, "servo") == 0) {
    JsonArray s = d["s"].as<JsonArray>();
    if (s.size() == 1) {
      detachServoByIndex(1);
      writeServoTarget(0, (int)s[0]);
    } else {
      if (s.size() >= 1) writeServoTarget(0, (int)s[0]);
      if (s.size() >= 2) writeServoTarget(1, (int)s[1]);
    }
    sendServoStatus("servo");
  } else if (strcmp(cmd, "servo_direct") == 0) {
    // Async: target set + return. Smooth motion loop'ta uygulanır.
    int idx = d["idx"] | 0;
    int deg = d["deg"] | 90;
    if (idx == 1 || idx == 2) {
      uint8_t servo_idx = (uint8_t)(idx - 1);
      writeServoTargetDirect(servo_idx, deg);
      sendServoStatus("servo_direct");
    } else {
      sendAck("servo_direct", false);
    }
  } else if (strcmp(cmd, "servo_sweep") == 0) {
    int idx = d["idx"] | 0;
    int lo = constrain((int)(d["lo"] | 60), 0, 180);
    int hi = constrain((int)(d["hi"] | 120), 0, 180);
    int reps = constrain((int)(d["reps"] | 3), 1, 10);
    int hold_ms = constrain((int)(d["hold_ms"] | 700), 100, 3000);
    if (idx == 1 || idx == 2) {
      uint8_t servo_idx = (uint8_t)(idx - 1);
      for (int i = 0; i < reps; i++) {
        writeServoTargetDirect(servo_idx, lo);
        // Non-blocking wait: smooth motion + step motor + serial poll devam etsin
        uint32_t t0 = millis();
        while (millis() - t0 < (uint32_t)hold_ms) {
          servoSmoothStep();
          for (int s = 0; s < 4; s++) stepper[s].run();
        }
        writeServoTargetDirect(servo_idx, hi);
        t0 = millis();
        while (millis() - t0 < (uint32_t)hold_ms) {
          servoSmoothStep();
          for (int s = 0; s < 4; s++) stepper[s].run();
        }
      }
      writeServoTargetDirect(servo_idx, 90);
      uint32_t t0 = millis();
      while (millis() - t0 < (uint32_t)hold_ms) {
        servoSmoothStep();
        for (int s = 0; s < 4; s++) stepper[s].run();
      }
      detachServoByIndex(servo_idx);
      sendServoStatus("servo_sweep");
    } else {
      sendAck("servo_sweep", false);
    }
  } else if (strcmp(cmd, "servo_center") == 0) {
    writeServoTarget(0, 90);
    writeServoTarget(1, 90);
    sendServoStatus("servo_center");
  } else if (strcmp(cmd, "servo_status") == 0) {
    sendServoStatus();
  } else if (strcmp(cmd, "servo_detach") == 0) {
    int idx = d["idx"] | 0;
    if (idx == 1 || idx == 0) detachServoByIndex(0);
    if (idx == 2 || idx == 0) detachServoByIndex(1);
    sendServoStatus("servo_detach");
  } else if (strcmp(cmd, "servo_attach") == 0) {
    int idx = d["idx"] | 0;
    if (idx == 1 || idx == 0) attachServoByIndex(0);
    if (idx == 2 || idx == 0) attachServoByIndex(1);
    sendServoStatus("servo_attach");
  } else if (strcmp(cmd, "en") == 0) {
    setMotorsEnabled(((int)d["on"]) != 0);
    sendAck("en");
  } else if (strcmp(cmd, "hold") == 0) {
    for (int i = 0; i < 4; i++) {
      long cur = stepper[i].currentPosition();
      stepper[i].setCurrentPosition(cur);
      stepper[i].moveTo(cur);
      joint[i].target_steps = (int32_t)cur;
    }
    sendAck("hold");
  } else if (strcmp(cmd, "hold_axes") == 0) {
    JsonArray m = d["m"].as<JsonArray>();
    for (int i = 0; i < 4 && i < (int)m.size(); i++) {
      if (((int)m[i]) != 0) {
        long cur = stepper[i].currentPosition();
        stepper[i].setCurrentPosition(cur);
        stepper[i].moveTo(cur);
        joint[i].target_steps = (int32_t)cur;
      }
    }
    sendAck("hold_axes");
  } else if (strcmp(cmd, "park") == 0) {
    float vdeg = d["v"] | 3.0f;
    float adeg = d["a"] | 6.0f;
    setMotorsEnabled(true);
    moveToParkPose(vdeg, adeg);
    sendAck("park");
  } else if (strcmp(cmd, "soft_stop") == 0) {
    for (int i = 0; i < 4; i++) stepper[i].stop();
    sendAck("soft_stop");
  } else if (strcmp(cmd, "stop") == 0) {
    for (int i = 0; i < 4; i++) stepper[i].stop();
    sendAck("stop");
  } else if (strcmp(cmd, "home") == 0) {
    // TODO: endstop + yavaş geri hareket + encoder sıfırlama
    for (int i = 0; i < 4; i++) stepper[i].setCurrentPosition(0);
    sendAck("home");
  } else if (strcmp(cmd, "set_pos") == 0) {
    // PC host tarafindan hesaplanmis mevcut joint acilarini step counter'a yaz.
    // Boot-once homing icin: PC host encoder'dan raw aldi, raw_zero ile joint_deg hesapladi,
    // su komutla firmware'e bildirir. Stepper hedefi de o ana sabitlenir (hareket olmaz).
    JsonArray jp = d["j"].as<JsonArray>();
    for (int i = 0; i < 4 && i < (int)jp.size(); i++) {
      float deg = (float)jp[i];
      long steps = (long)(deg * STEPS_PER_DEG);
      stepper[i].setCurrentPosition(steps);
      stepper[i].moveTo(steps);  // hareket etmesin
      joint[i].target_steps = (int32_t)steps;
    }
    sendAck("set_pos");
  } else if (strcmp(cmd, "ping") == 0) {
    sendAck("pong");
  } else if (strcmp(cmd, "scan_i2c") == 0) {
    sendI2CScan();
  } else if (strcmp(cmd, "diag") == 0) {
    sendDiag();
  } else if (strcmp(cmd, "enc_snapshot") == 0) {
    sendEncoderSnapshot();
  } else if (strcmp(cmd, "enc_scan") == 0) {
    sendEncoderChannelScan();
  } else if (strcmp(cmd, "set_current") == 0) {
    JsonArray j = d["j"].as<JsonArray>();
    StaticJsonDocument<256> r;
    r["ack"] = true;
    r["msg"] = "set_current";
    JsonArray applied = r.createNestedArray("applied_mA");
    for (int i = 0; i < 4 && i < (int)j.size(); i++) {
      uint16_t mA = (uint16_t)constrain((int)j[i], 0, 1500);
      tmc[i].rms_current(mA);
      applied.add(mA);
    }
    serializeJson(r, Serial);
    Serial.println();
  } else if (strcmp(cmd, "battery_config") == 0) {
    if (d.containsKey("enabled")) battery_sense_enabled = ((int)d["enabled"]) != 0;
    if (d.containsKey("auto_park")) battery_auto_park_enabled = ((int)d["auto_park"]) != 0;
    if (d.containsKey("divider")) battery_divider_ratio = constrain((float)d["divider"], 1.0f, 50.0f);
    if (d.containsKey("warn_v")) battery_warn_v = constrain((float)d["warn_v"], 0.0f, 60.0f);
    if (d.containsKey("critical_v")) battery_critical_v = constrain((float)d["critical_v"], 0.0f, 60.0f);
    if (d.containsKey("shutdown_v")) battery_shutdown_v = constrain((float)d["shutdown_v"], 0.0f, 60.0f);
    if (d.containsKey("clear_latch") && ((int)d["clear_latch"]) != 0) {
      battery_low_latched = false;
      park_requested_by_battery = false;
    }

    StaticJsonDocument<320> r;
    r["ack"] = true;
    r["msg"] = "battery_config";
    r["enabled"] = battery_sense_enabled;
    r["auto_park"] = battery_auto_park_enabled;
    r["divider"] = battery_divider_ratio;
    r["warn_v"] = battery_warn_v;
    r["critical_v"] = battery_critical_v;
    r["shutdown_v"] = battery_shutdown_v;
    if (battery_sense_enabled && !isnan(battery_voltage_v)) r["battery_v"] = battery_voltage_v;
    else r["battery_v"] = nullptr;
    serializeJson(r, Serial);
    Serial.println();
  } else if (strcmp(cmd, "battery_status") == 0) {
    StaticJsonDocument<320> r;
    r["ack"] = true;
    r["msg"] = "battery_status";
    r["enabled"] = battery_sense_enabled;
    r["auto_park"] = battery_auto_park_enabled;
    r["divider"] = battery_divider_ratio;
    r["warn_v"] = battery_warn_v;
    r["critical_v"] = battery_critical_v;
    r["shutdown_v"] = battery_shutdown_v;
    r["raw"] = battery_raw_adc;
    if (battery_sense_enabled && !isnan(battery_voltage_v)) r["battery_v"] = battery_voltage_v;
    else r["battery_v"] = nullptr;
    r["latched"] = battery_low_latched;
    serializeJson(r, Serial);
    Serial.println();
  } else if (strcmp(cmd, "tmc_reinit") == 0) {
    // Setup() sirasinda VMOT henuz hazir olmadigi icin TMC NACK verdi ise
    // bu komut runtime'da tum suruculeri yeniden init eder.
    StaticJsonDocument<512> r;
    r["ack"] = true;
    r["msg"] = "tmc_reinit";
    JsonArray ifc_before = r.createNestedArray("ifcnt_before");
    JsonArray ifc_after = r.createNestedArray("ifcnt_after");
    JsonArray delta = r.createNestedArray("delta");
    uint8_t before[4];
    for (int i = 0; i < 4; i++) {
      before[i] = tmc[i].IFCNT();
      ifc_before.add(before[i]);
    }
    for (int i = 0; i < 4; i++) {
      tmc[i].begin();
      tmc[i].toff(4);
      tmc[i].rms_current(RMS_CURRENT[i]);
      tmc[i].microsteps(MICROSTEPS);
      tmc[i].pwm_autoscale(true);
      tmc[i].en_spreadCycle(false);
    }
    for (int i = 0; i < 4; i++) {
      uint8_t after = tmc[i].IFCNT();
      ifc_after.add(after);
      delta.add((uint8_t)(after - before[i]));
    }
    serializeJson(r, Serial);
    Serial.println();
  } else if (strcmp(cmd, "enc_disable") == 0) {
    encoder_disabled = ((int)d["on"]) != 0;
    sendAck("enc_disable");
  } else if (strcmp(cmd, "tmc_status") == 0) {
    // Her TMC2209 icin UART uzerinden version + IFCNT + DRV_STATUS oku.
    // version() -> 0x21 (TMC2209). 0xFF veya 0x00 donerse UART iletisim YOK.
    // IFCNT -> bir set_current sonrasi 1 artmali (gerceken yazildi mi).
    StaticJsonDocument<512> r;
    r["ack"] = true;
    r["msg"] = "tmc_status";
    JsonArray addr = r.createNestedArray("addr");
    JsonArray ver = r.createNestedArray("version");
    JsonArray ifcnt = r.createNestedArray("ifcnt");
    JsonArray drv = r.createNestedArray("drv_status");
    JsonArray online = r.createNestedArray("online");
    for (int i = 0; i < 4; i++) {
      uint8_t v = tmc[i].version();
      uint8_t cnt = tmc[i].IFCNT();
      uint32_t s = tmc[i].DRV_STATUS();
      bool comm_ok = (v == 0x21);
      addr.add(TMC_ADDR[i]);
      ver.add(v);
      ifcnt.add(cnt);
      drv.add(s);
      online.add(comm_ok);
    }
    serializeJson(r, Serial);
    Serial.println();
  } else {
    sendAck("unknown", false);
  }
}

void pollSerial() {
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n') {
      doc.clear();
      DeserializationError err = deserializeJson(doc, lineBuf);
      if (!err) handleCommand(doc);
      else sendAck("parse_err", false);
      lineBuf = "";
    } else if (c != '\r') {
      lineBuf += c;
      if (lineBuf.length() > JSON_BUF) lineBuf = "";  // taşma koruması
    }
  }
}

// ---------- Setup ----------
void setup() {
  pinMode(EN_PIN, OUTPUT);
  setMotorsEnabled(false);                // başlangıçta motorlar serbest

  Serial.begin(115200);                   // USB-Serial (hız ignore on Teensy)
  while (!Serial && millis() < 2000) {}
  Serial.println("{\"ack\":true,\"msg\":\"boot_start\"}");
  analogReadResolution(12);

  TMC_SERIAL.begin(115200);
  TMC_SERIAL.setTimeout(50);              // <-- short timeout: motor power yoksa hang yapma
  for (int i = 0; i < 4; i++) {
    // Defensive bring-up: motor güç yoksa TMC cevap vermez. version() 0 veya 0xFF
    // dönerse o ekseni atla ve Serial'a log yaz; sürücü STEP/DIR pinlerinden
    // hala default ayarlarla hareket edebilir (sadece akım/microstep ayarlanmaz).
    uint8_t ver = tmc[i].version();
    bool tmc_alive = (ver != 0 && ver != 0xFF);
    Serial.print("{\"ack\":true,\"msg\":\"tmc_probe\",\"axis\":");
    Serial.print(i);
    Serial.print(",\"ver\":");
    Serial.print(ver);
    Serial.print(",\"ok\":");
    Serial.print(tmc_alive ? "true" : "false");
    Serial.println("}");
    if (tmc_alive) {
      tmc[i].begin();
      tmc[i].toff(4);
      tmc[i].rms_current(RMS_CURRENT[i]);
      tmc[i].microsteps(MICROSTEPS);
      tmc[i].pwm_autoscale(true);
      tmc[i].en_spreadCycle(false);
    }
    stepper[i].setMaxSpeed(MAX_SPEED[i]);
    stepper[i].setAcceleration(MAX_ACCEL[i]);
  }

  Wire.begin();
  Wire.setClock(100000);

  // BOOT-ONCE encoder snapshot. Loop'ta encoder okumayi KAPATIYORUZ (encoder_disabled=true
  // default), cunku surekli okuma I2C lockup'a yol acip motor loop'unu starve ediyor.
  // Bunun yerine setup'ta tek seferlik okuma yapilir, deger telemetri'de PC host'a gider,
  // PC host raw_zero ile joint_deg hesaplayip `set_pos` komutuyla geri gonderir.
  delay(20);  // I2C bus stabilize
  for (int i = 0; i < 4; i++) {
    uint16_t raw = 0;
    if (as5600Read(ENC_CHANNELS[i], raw)) {
      joint[i].encoder_raw = raw;
      joint[i].encoder_deg = raw * (360.0f / 4096.0f);
    }
  }
  Serial.print("{\"ack\":true,\"msg\":\"boot_enc\",\"deg\":[");
  for (int i = 0; i < 4; i++) {
    Serial.print(joint[i].encoder_deg, 3);
    if (i < 3) Serial.print(',');
  }
  Serial.println("]}");

  idleServoPin(SERVO1_PIN);
  idleServoPin(SERVO2_PIN);

  sendAck("boot");
}

// ---------- Ana döngü ----------
void loop() {
  // 1) Step motor adımlama — mümkün olduğu kadar sık çağrılmalı
  for (int i = 0; i < 4; i++) stepper[i].run();

  // 1b) Servo smooth motion — her tick'te en fazla 1° hareket
  servoSmoothStep();

  // 2) Komut pompası
  pollSerial();

  if (motors_enabled && !command_timeout_latched && (millis() - last_cmd_ms > CMD_TIMEOUT_MS)) {
    for (int i = 0; i < 4; i++) stepper[i].stop();
    command_timeout_latched = true;
  }

  // 3) Sensör + telemetri (periyodik)
  uint32_t now = millis();
  if (now - last_tlm_ms >= TLM_PERIOD_MS) {
    last_tlm_ms = now;

    // Encoderlar (encoder_disabled iken atla — I2C bus tikalip loop'u yememeli)
    if (!encoder_disabled) {
      for (int i = 0; i < 4; i++) {
        uint16_t raw;
        if (as5600Read(ENC_CHANNELS[i], raw)) {
          joint[i].encoder_raw = raw;
          joint[i].encoder_deg = raw * (360.0f / 4096.0f);
        }
      }
    }

    updateBatteryVoltage();
    sendTelemetry();
  }
}
