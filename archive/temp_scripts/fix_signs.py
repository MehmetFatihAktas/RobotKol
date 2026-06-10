"""J2 sign yanlis (uzaklasma icin clamp olur) + J4 yon tekrar test."""
import json
from pathlib import Path

p = Path(r"C:\Users\mehme\Desktop\RobotKOL\pc_host\autonomy\config\phone_ip_teensy.example.json")
with p.open("r", encoding="utf-8") as f:
    c = json.load(f)

t = c["teensy"]
print("ESKI signs:")
print(f"  j1: {t['j1_sign']}  j2: {t['j2_sign']}  j3: {t['j3_sign']}  j4: {t['j4_sign']}")

# J2_sign DUZELT: uzaklasma icin J2 negatif yone gitmeli (yatak)
# Eski -1 ile: distance - * step * -1 = pozitif -> limit clamp -> hareket yok
# Yeni +1 ile: distance - * step * +1 = negatif -> J2 yatislir -> uzaklasma ✓
t["j2_sign"] = +1.0

# J4_sign tekrar -1 (yon testi): kullanici "asagi bukuyor" dedi, +1 yanlisti
t["j4_sign"] = -1.0

with p.open("w", encoding="utf-8") as f:
    json.dump(c, f, indent=2, ensure_ascii=False)

print()
print("YENI signs:")
print(f"  j1: {t['j1_sign']}  j2: {t['j2_sign']}  j3: {t['j3_sign']}  j4: {t['j4_sign']}")
print()
print("DEGISIM:")
print("  j2_sign: -1 -> +1  (distance UZAKLAS icin J2 yatislir, clamp sorunu cozulur)")
print("  j4_sign: +1 -> -1  (kullanici yukari kalkinca robot yukari baksin)")
