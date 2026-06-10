"""pc_host config'i linear mantiga gec + hareket gorunur olsun."""
import json
from pathlib import Path

p = Path(r"C:\Users\mehme\Desktop\RobotKOL\pc_host\autonomy\config\phone_ip_teensy.example.json")
with p.open("r", encoding="utf-8") as f:
    c = json.load(f)

t = c["teensy"]
t.setdefault("sequential", {})
t["sequential"]["enabled"] = False
t["sequential"]["_comment"] = (
    "KAPALI (2026-06-09): linear -> J2 ve J3 ayni anda hareket eder. "
    "Sequential J2 baslangic limit disindayken takiliyor."
)
t["j2_step_deg"] = 0.50
t["j3_step_deg"] = 0.50
t["speed_deg_s"] = 6.0
t["accel_deg_s2"] = 12.0

c.setdefault("tracking", {})
c["tracking"]["command_scale"] = 0.12
c["tracking"]["size_deadband"] = 0.015

with p.open("w", encoding="utf-8") as f:
    json.dump(c, f, indent=2, ensure_ascii=False)

print("pc_host config guncellendi:")
print("  sequential.enabled  :", t["sequential"]["enabled"])
print("  j2_step / j3_step   :", t["j2_step_deg"], "/", t["j3_step_deg"])
print("  speed / accel       :", t["speed_deg_s"], "/", t["accel_deg_s2"])
print("  command_scale       :", c["tracking"]["command_scale"])
print("  size_deadband       :", c["tracking"]["size_deadband"])
print("  j2_sign / j3_sign   :", t["j2_sign"], "/", t["j3_sign"])
print("  joint_limits J2/J3  :", t["joint_limits_deg"][1], "/", t["joint_limits_deg"][2])
