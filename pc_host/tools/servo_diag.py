"""Servo tanı: ping + sevo_direct + tüm yanıtları oku."""
import argparse, json, time
import serial

def send(p, payload):
    p.write((json.dumps(payload) + "\n").encode())
    return payload

def drain(p, seconds=0.5):
    end = time.monotonic() + seconds
    out = []
    while time.monotonic() < end:
        try:
            ln = p.readline().decode("utf-8", errors="ignore").strip()
        except Exception:
            continue
        if ln:
            out.append(ln)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM5")
    args = ap.parse_args()
    p = serial.Serial(args.port, 115200, timeout=0.3)
    time.sleep(0.6)
    p.reset_input_buffer()

    print("\n=== SERVO TANI ===\n")
    print("[1] ping...")
    send(p, {"cmd": "ping"})
    for ln in drain(p, 0.5):
        print(f"    < {ln}")

    print("\n[2] servo_direct idx=1 deg=80 (pin 14)...")
    send(p, {"cmd": "servo_direct", "idx": 1, "deg": 80})
    for ln in drain(p, 0.8):
        print(f"    < {ln}")

    print("\n[3] servo_direct idx=2 deg=80 (pin 15)...")
    send(p, {"cmd": "servo_direct", "idx": 2, "deg": 80})
    for ln in drain(p, 0.8):
        print(f"    < {ln}")

    print("\n[4] 2 saniye telemetri ornegi (servo_attached + servo_deg gor)...")
    samples = drain(p, 2.0)
    # Sadece telemetri (timestamp_ms olan) ve servo bilgisi olan satirlari göster
    shown = 0
    for ln in samples:
        try:
            j = json.loads(ln)
        except:
            continue
        if "servo_attached" in j or "servo_deg" in j:
            attached = j.get("servo_attached")
            sdeg = j.get("servo_deg")
            t = j.get("t", "?")
            print(f"    t={t}  servo_attached={attached}  servo_deg={sdeg}")
            shown += 1
            if shown >= 5:
                break
    if shown == 0:
        print("    !! Telemetride servo_attached/servo_deg gelmedi")

    p.close()
    print("\nBitti.")

if __name__ == "__main__":
    main()
