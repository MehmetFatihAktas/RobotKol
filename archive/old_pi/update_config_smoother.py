"""pc_host config: takip yumusak + ortalama dogru olsun."""
import json
from pathlib import Path

p = Path(r"C:\Users\mehme\Desktop\RobotKOL\pc_host\autonomy\config\phone_ip_teensy.example.json")
with p.open("r", encoding="utf-8") as f:
    c = json.load(f)

t = c["teensy"]

# Yuz ortalama icin yumusak komut
t["j1_step_deg"] = 0.25   # J1 daha sakin (eskiden 0.35)
t["j4_step_deg"] = 0.20   # J4 daha sakin (eskiden 0.30)
t["j2_step_deg"] = 0.30   # J2 orta hizda (eskiden 0.50)
t["j3_step_deg"] = 0.30   # J3 orta hizda (eskiden 0.50)
t["speed_deg_s"] = 4.0    # eskiden 6.0
t["accel_deg_s2"] = 8.0   # eskiden 12.0
t["intent_deadband"] = 0.10  # eskiden 0.12, daha hassas

# Sequential kapali kalsin (J2+J3 birlikte)
t.setdefault("sequential", {})["enabled"] = False

# Tracking ayarlari - ortalama icin uygun seviye
c.setdefault("tracking", {})
c["tracking"]["command_scale"] = 0.20      # eskiden 0.12 (cok agressifti) -> 0.20 daha sakin
c["tracking"]["size_deadband"] = 0.025     # eskiden 0.015, gurultuye dayanikli
c["tracking"]["x_deadband"] = 0.025        # yatay ortalama icin
c["tracking"]["y_deadband"] = 0.025        # dikey ortalama icin
c["tracking"]["center_ema_alpha"] = 0.40   # filtreleme orta (eski 0.35)
c["tracking"]["size_ema_alpha"] = 0.30     # filtreleme orta (eski 0.25)

with p.open("w", encoding="utf-8") as f:
    json.dump(c, f, indent=2, ensure_ascii=False)

print("Config yumusatildi:")
print(f"  j1_step (yaw)      : {t['j1_step_deg']}")
print(f"  j4_step (vertical) : {t['j4_step_deg']}")
print(f"  j2_step / j3_step  : {t['j2_step_deg']} / {t['j3_step_deg']}")
print(f"  speed / accel      : {t['speed_deg_s']} / {t['accel_deg_s2']}")
print(f"  intent_deadband    : {t['intent_deadband']}")
print(f"  command_scale      : {c['tracking']['command_scale']}")
print(f"  x/y deadband       : {c['tracking']['x_deadband']} / {c['tracking']['y_deadband']}")
print(f"  size_deadband      : {c['tracking']['size_deadband']}")
print(f"  sequential         : {t['sequential']['enabled']}")
