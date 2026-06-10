"""Dashboard state endpoint'inden otonom demo durumunu cek + analiz et."""
from __future__ import annotations
import json
import time
import urllib.request

def fetch(url, timeout=3.0):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def main():
    print("=== Otonom Tani ===\n")
    try:
        s = fetch("http://127.0.0.1:8790/api/state")
    except Exception as e:
        print(f"!! Dashboard'a baglanamadi: {e}")
        print("   start_safety_dashboard.ps1 calisiyor mu?")
        return

    a = s.get("autonomy", {}) or {}
    running = a.get("running")
    pid = a.get("pid")
    print(f"[1] Subprocess: running={running}  pid={pid}")
    if not running:
        print("   Demo subprocess CALISMIYOR. Dashboard'da BASLAT bas.")
        return

    t = a.get("telemetry", {}) or {}
    tee = t.get("teensy", {}) or {}
    print(f"\n[2] Tracking state: {t.get('state', '?')}")
    print(f"    Face valid: {t.get('face_valid')}")
    print(f"    Score: {t.get('score')}")
    print(f"    face_height_ratio: {t.get('face_height_ratio')}")
    print(f"\n[3] Intent degerleri:")
    print(f"    yaw_intent:      {t.get('yaw_intent')}")
    print(f"    vertical_intent: {t.get('vertical_intent')}")
    print(f"    distance_intent: {t.get('distance_intent')}")
    print(f"    roll_intent:     {t.get('roll_intent')}")
    print(f"    head_roll_deg:   {t.get('head_roll_deg')}")

    print(f"\n[4] Teensy intent durumu:")
    print(f"    mode:        {tee.get('mode')}")
    print(f"    sent:        {tee.get('sent')}")
    print(f"    targets_deg: {tee.get('targets_deg')}")
    print(f"    s1_servo:    {tee.get('s1_servo_deg')}")

    # 3 saniye sample al
    print("\n[5] 3 saniye boyunca distance_intent + target_deg degisimi:")
    print(f"    {'t':>5}  {'state':>10}  {'dist':>7}  {'J1':>7}  {'J2':>7}  {'J3':>7}  {'J4':>7}  sent")
    t0 = time.monotonic()
    while time.monotonic() - t0 < 3.0:
        try:
            s = fetch("http://127.0.0.1:8790/api/state", timeout=1.0)
            tlm = s.get("autonomy", {}).get("telemetry", {}) or {}
            tee = tlm.get("teensy", {}) or {}
            tgt = tee.get("targets_deg", [None]*4) or [None]*4
            tm = time.monotonic() - t0
            di = tlm.get("distance_intent")
            sent = tee.get("sent")
            print(f"    {tm:5.1f}  {str(tlm.get('state','?')):>10}  "
                  f"{str(round(di,3) if di is not None else '--'):>7}  "
                  f"{str(round(tgt[0],2) if tgt[0] is not None else '--'):>7}  "
                  f"{str(round(tgt[1],2) if tgt[1] is not None else '--'):>7}  "
                  f"{str(round(tgt[2],2) if tgt[2] is not None else '--'):>7}  "
                  f"{str(round(tgt[3],2) if tgt[3] is not None else '--'):>7}  "
                  f"{sent}")
        except Exception as e:
            print(f"    fetch hata: {e}")
        time.sleep(0.4)

    # Son 30 log satiri (subprocess stdout)
    logs = a.get("logs", []) or []
    print("\n[6] Subprocess son log satirlari (BOOT-ONCE HOME var mi bak):")
    for ln in logs[-30:]:
        if "BOOT-ONCE" in ln or "set_pos" in ln or "error" in ln.lower() or "warning" in ln.lower():
            print(f"    >>> {ln[:200]}")

    print("\n=== TANI ===")
    print("Bak:")
    print("- distance_intent surekli 0 veya cok kucukse: yuz statik durumda veya deadband icinde")
    print("- target_deg surekli ayni: ya kullanici sabit ya komut uygulanmiyor")
    print("- sent True ama target_deg sabit: distance_intent < deadband (0.12)")
    print("- sent True + target_deg degisiyorsa: KOMUT GIDIYOR, motor hareket etmiyorsa donanim")

if __name__ == "__main__":
    main()
