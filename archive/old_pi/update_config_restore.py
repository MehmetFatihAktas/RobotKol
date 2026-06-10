"""pc_host config'i ESKI calisan degerlere geri al + sequential KAPALI bırak."""
import json
from pathlib import Path

p = Path(r"C:\Users\mehme\Desktop\RobotKOL\pc_host\autonomy\config\phone_ip_teensy.example.json")
with p.open("r", encoding="utf-8") as f:
    c = json.load(f)

t = c["teensy"]

# ESKI calisan degerler (yuz ortalama dogru calistigi zamanki)
t["j1_step_deg"] = 0.35
t["j2_step_deg"] = 0.40
t["j3_step_deg"] = 0.40
t["j4_step_deg"] = 0.30
t["speed_deg_s"] = 4.0
t["accel_deg_s2"] = 8.0
t["intent_deadband"] = 0.12

# Sequential KAPALI -> J2 ve J3 birlikte (sequential'da takiliyordu)
t.setdefault("sequential", {})
t["sequential"]["enabled"] = False

# Tracking ayarlari - ESKI default (yuz ortalama icin uygun)
c.setdefault("tracking", {})
c["tracking"]["command_scale"] = 0.25
c["tracking"]["x_deadband"] = 0.030
c["tracking"]["y_deadband"] = 0.030
c["tracking"]["size_deadband"] = 0.035
c["tracking"]["center_ema_alpha"] = 0.35
c["tracking"]["size_ema_alpha"] = 0.25

with p.open("w", encoding="utf-8") as f:
    json.dump(c, f, indent=2, ensure_ascii=False)

print("Config eski calisan degerlere alindi + sequential KAPALI:")
print(f"  j1_step / j4_step  : {t['j1_step_deg']} / {t['j4_step_deg']}")
print(f"  j2_step / j3_step  : {t['j2_step_deg']} / {t['j3_step_deg']}")
print(f"  speed / accel      : {t['speed_deg_s']} / {t['accel_deg_s2']}")
print(f"  intent_deadband    : {t['intent_deadband']}")
print(f"  command_scale      : {c['tracking']['command_scale']}")
print(f"  x/y deadband       : {c['tracking']['x_deadband']} / {c['tracking']['y_deadband']}")
print(f"  size_deadband      : {c['tracking']['size_deadband']}")
print(f"  sequential         : {t['sequential']['enabled']} (LINEAR mode)")
print(f"  j2/j3 sign         : {t['j2_sign']} / {t['j3_sign']}")
print(f"  j1/j4 sign         : {t['j1_sign']} / {t['j4_sign']}")
