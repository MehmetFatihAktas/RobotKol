"""Sign yonlerini cevir + test et."""
import json
from pathlib import Path

p = Path(r"C:\Users\mehme\Desktop\RobotKOL\pc_host\autonomy\config\phone_ip_teensy.example.json")
with p.open("r", encoding="utf-8") as f:
    c = json.load(f)

t = c["teensy"]
print("ESKI signs:")
print(f"  j1_sign: {t.get('j1_sign')}   (yatay takip)")
print(f"  j2_sign: {t.get('j2_sign')}   (mesafe - arkaya yatis)")
print(f"  j3_sign: {t.get('j3_sign')}   (mesafe - uzanma)")
print(f"  j4_sign: {t.get('j4_sign')}   (dikey takip)")

# J4 sign cevir: kullanici yukari cikinca robot yukari baksin
t["j4_sign"] = +1.0

# J1 testen sonra ayarlanir, su an dokunmuyoruz

with p.open("w", encoding="utf-8") as f:
    json.dump(c, f, indent=2, ensure_ascii=False)

print()
print("YENI signs (j4 cevrildi):")
print(f"  j1_sign: {t.get('j1_sign')}")
print(f"  j2_sign: {t.get('j2_sign')}")
print(f"  j3_sign: {t.get('j3_sign')}")
print(f"  j4_sign: {t.get('j4_sign')}  <- DEGISTI")
print()
print("Demoyu DURDUR + BASLAT yap, sonra yukari/asagi kalkip test et.")
