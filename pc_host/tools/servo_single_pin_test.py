"""Tek pin servo test. idx parametresi ile pin secilir.

Kullanim:
    python pc_host\\servo_single_pin_test.py --idx 1     # pin 14
    python pc_host\\servo_single_pin_test.py --idx 2     # pin 15
"""
from __future__ import annotations
import argparse, json, time
import serial

def send(p, payload):
    p.write((json.dumps(payload) + "\n").encode())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--idx", type=int, required=True, choices=[1, 2])
    ap.add_argument("--port", default="COM5")
    args = ap.parse_args()

    pin = 14 if args.idx == 1 else 15
    print(f"\n=== Servo idx={args.idx} (pin {pin}) testi ===")
    print(f"15 saniye boyunca 70 - 110 arasi BUYUK hareketler yapacak.")
    print(f"Servo DONUYORSA gozle gor.\n")

    p = serial.Serial(args.port, 115200, timeout=0.3)
    time.sleep(0.6)
    p.reset_input_buffer()

    # Genis hareket + tekrar
    sequence = [90, 70, 90, 110, 90, 70, 110, 90, 70, 110, 90]
    for deg in sequence:
        send(p, {"cmd": "servo_direct", "idx": args.idx, "deg": deg})
        print(f"  idx={args.idx} -> {deg} derece")
        time.sleep(1.2)

    p.close()
    print("\nBitti. Bana 'döndü' veya 'dönmedi' yaz.")

if __name__ == "__main__":
    main()
