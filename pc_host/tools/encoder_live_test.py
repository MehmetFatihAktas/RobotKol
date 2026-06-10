"""Hizli encoder canlilik testi (10 sn).

Teensy'ye baglan, encoder bypass'i ac, telemetri'den enc_deg degerlerini
canli izle. Kullanici kolu hareket ettirirken degisiyorlarsa -> encoder
calisiyor (homing yapilabilir). Sabit kaliyorsa veya hep 0 ise -> I2C
lockup, firmware yamasi gerekiyor.

Kullanim:
    python pc_host\\test_encoder_live.py --port COM5
"""

from __future__ import annotations

import argparse
import json
import time

import serial


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM5")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--seconds", type=float, default=10.0)
    args = ap.parse_args()

    print(f"\n=== Encoder canli test ({args.seconds}sn) ===\n")
    port = serial.Serial(args.port, args.baud, timeout=0.3)
    time.sleep(0.5)
    port.reset_input_buffer()

    def send(d):
        port.write((json.dumps(d) + "\n").encode())

    # Motor disable + encoder ENABLE
    send({"cmd": "en", "on": 0})
    time.sleep(0.2)
    send({"cmd": "enc_disable", "on": 0})
    time.sleep(0.5)

    print("Motorlar kapali, encoder bypass acildi.")
    print("KOLU HAREKET ETTIR - asagidaki sayilar her saniye degismeli:\n")
    print(f"  {'t':>5} {'enc[0] J1':>11} {'enc[1] J2':>11} {'enc[2] J3':>11} {'enc[3] J4':>11}")
    print("  " + "-" * 56)

    t0 = time.monotonic()
    last_enc = [None, None, None, None]
    change_count = [0, 0, 0, 0]
    sample_count = 0

    while time.monotonic() - t0 < args.seconds:
        try:
            line = port.readline().decode("utf-8", errors="ignore").strip()
        except Exception:
            continue
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        enc = msg.get("enc_deg")
        if not isinstance(enc, list) or len(enc) < 4:
            continue

        sample_count += 1
        t = time.monotonic() - t0

        # Her 0.5 sn bir satir yaz
        if sample_count % 10 == 1:
            print(f"  {t:5.1f} {enc[0]:11.2f} {enc[1]:11.2f} {enc[2]:11.2f} {enc[3]:11.2f}")

        # Degisim takip
        for i in range(4):
            if last_enc[i] is not None and abs(enc[i] - last_enc[i]) > 0.5:
                change_count[i] += 1
            last_enc[i] = enc[i]

    port.close()
    print()
    print(f"Toplam telemetri sample: {sample_count}")
    print(f"Encoder degisim sayisi (axis basina): {change_count}")
    print()
    if sample_count == 0:
        print("!! HATA: Telemetri hic gelmedi. Teensy bagli mi? Reset gerek mi?")
    elif all(c == 0 for c in change_count):
        print("!! UYARI: Encoder degerleri HIC DEGISMEDI.")
        print("   - Tum degerler 0 ise: I2C lockup, encoder okunmuyor")
        print("   - Stale sabit deger ise: encoder ilk okumadan sonra dondu (lockup)")
        print("   - Cozum: GPT firmware yamasi gerekli (state-machine + recovery)")
    elif all(c > 0 for c in change_count):
        print("++ HARIKA: Tum 4 encoder canli, hareketle degisiyor.")
        print("   Encoder homing yapabilir, park manuel hizalama kalkabilir.")
    else:
        sayan = [i for i, c in enumerate(change_count) if c > 0]
        donuk = [i for i, c in enumerate(change_count) if c == 0]
        print(f"+- KISMI: {sayan} eksen calisiyor, {donuk} eksen donuk/yok.")
        print("   Donuk eksenlerin mux kanali/kablo/AS5600 modulu kontrol edilmeli.")


if __name__ == "__main__":
    main()
