"""3 sn canli telemetri snapshot - hangi eklem ne yapiyor gor."""
import json, time, urllib.request as u

def fetch(url):
    return json.loads(u.urlopen(url, timeout=2).read())

print("=== 3 sn telemetri ===")
print(f'{"t":>4}  {"state":>10}  {"yaw":>7}  {"vert":>7}  {"dist":>7}  '
      f'{"J1":>7}  {"J2":>7}  {"J3":>7}  {"J4":>7}  sent  '
      f'{"face_x":>7}  {"face_y":>7}  {"face_h":>7}')
t0 = time.monotonic()
while time.monotonic() - t0 < 3.0:
    try:
        s = fetch("http://127.0.0.1:8790/api/state")
        a = s.get("autonomy", {}) or {}
        tl = a.get("telemetry", {}) or {}
        tee = tl.get("teensy", {}) or {}
        tgt = tee.get("targets_deg") or [None]*4
        fc = tl.get("filtered_center_norm")
        fx = fc[0] if fc else None
        fy = fc[1] if fc else None
        fh = tl.get("face_height_ratio")
        tm = time.monotonic() - t0
        def fmt(v, d=3):
            return ("--" if v is None else round(v, d))
        print(f"{tm:4.1f}  {str(tl.get('state','?'))[:10]:>10}  "
              f"{fmt(tl.get('yaw_intent', 0)):>7}  "
              f"{fmt(tl.get('vertical_intent', 0)):>7}  "
              f"{fmt(tl.get('distance_intent', 0)):>7}  "
              f"{fmt(tgt[0], 2):>7}  "
              f"{fmt(tgt[1], 2):>7}  "
              f"{fmt(tgt[2], 2):>7}  "
              f"{fmt(tgt[3], 2):>7}  "
              f"{tee.get('sent')}  "
              f"{fmt(fx):>7}  {fmt(fy):>7}  {fmt(fh):>7}")
    except Exception as e:
        print("hata:", e)
    time.sleep(0.4)

print()
print("Analiz ipuclari:")
print("- J1, J2, J3, J4 SABIT kaliyorsa: ya intent kucuk ya da limit clamp")
print("- J4 surekli + yonde artiyorsa: vertical_intent + + j4_sign -> kamera asagi")
print("- J4 surekli - yonde azaliyorsa: vertical_intent + + j4_sign + -> kamera yukari")
print("- yaw_intent ~ 0 -> yuz yatayda merkezde, J1 hareket etmez (normal)")
print("- distance_intent kucukse (deadband 0.12 alti) -> J2/J3 durur")
