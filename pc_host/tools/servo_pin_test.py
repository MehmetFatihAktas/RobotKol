"""Servo pin testi.

idx=1 (pin 14) ve idx=2 (pin 15) sirayla yumusak hareket eder.
Kullanici hangisinin DONDUGUNU gozler.

Kullanim:
    python pc_host\\servo_pin_test.py --port COM5

Once dashboard ve demo'yu kapat (COM5 bos olmali).
"""
from __future__ import annotations

import argparse
import json
import time

import serial


def send(p, payload, label=""):
    p.write((json.dumps(payload) + "\n").encode())
    print(f"  >> {label}: {payload}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM5")
    args = ap.parse_args()

    print("\n=== Servo Pin Testi ===\n")
    print("Bekleyeceksin: idx=1 (pin 14) hareket eder, sonra idx=2 (pin 15) hareket eder.")
    print("Hangisinin GERCEKTEN dondugunu not et.\n")

    port = serial.Serial(args.port, 115200, timeout=0.3)
    time.sleep(0.6)
    port.reset_input_buffer()

    # Ping
    send(port, {"cmd": "ping"}, "ping")
    time.sleep(0.3)

    # IDX=1 testi
    print("\n[1] idx=1 (pin 14 / aktif servo) testi...")
    print("    3 saniye: 90 -> 75 -> 90 -> 105 -> 90 yumusak gidis")
    for deg in (90, 75, 90, 105, 90):
        send(port, {"cmd": "servo_direct", "idx": 1, "deg": deg}, f"idx=1 deg={deg}")
        time.sleep(0.6)

    time.sleep(1.0)
    print("\n[2] idx=2 (pin 15 / devre disi servo) testi...")
    print("    3 saniye: 90 -> 80 -> 90 -> 100 -> 90 yumusak gidis")
    for deg in (90, 80, 90, 100, 90):
        send(port, {"cmd": "servo_direct", "idx": 2, "deg": deg}, f"idx=2 deg={deg}")
        time.sleep(0.6)

    print("\n[3] Bitti. Ne goruyorsun?")
    print("    - idx=1 (pin 14) donduyse: yazilimimiz dogru, calisan servo pin 14'te")
    print("    - idx=2 (pin 15) donduyse: gercek servo pin 15'te. Firmware pin map'i tekrar degistirmek lazim")
    print("    - hicbiri donmediyse: servo guc rail kontrol et (5V besleme)\n")
    port.close()


if __name__ == "__main__":
    main()
