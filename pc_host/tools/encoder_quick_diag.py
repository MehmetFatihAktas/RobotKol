"""Hizli encoder teshis: bir kac komut + telemetri ornek + analiz."""
from __future__ import annotations
import argparse
import json
import time
import serial


def send(port, payload):
    port.write((json.dumps(payload) + "\n").encode())


def read_lines(port, seconds):
    end = time.monotonic() + seconds
    out = []
    while time.monotonic() < end:
        try:
            ln = port.readline().decode("utf-8", errors="ignore").strip()
        except Exception:
            continue
        if not ln:
            continue
        try:
            out.append(json.loads(ln))
        except json.JSONDecodeError:
            pass
    return out


def find(msgs, key, value=None):
    for m in msgs:
        if key in m:
            if value is None or m.get(key) == value:
                return m
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM5")
    args = ap.parse_args()

    print(f"\n=== Encoder hizli teshis @ {args.port} ===\n")
    port = serial.Serial(args.port, 115200, timeout=0.3)
    time.sleep(0.6)
    port.reset_input_buffer()

    print("[1] ping...")
    send(port, {"cmd": "ping"})
    msgs = read_lines(port, 0.5)
    pong = find(msgs, "msg", "pong")
    print("    pong:", "OK" if pong else "YOK")

    print("[2] motor disable + sustur (CMD_TIMEOUT korumasi icin)...")
    send(port, {"cmd": "en", "on": 0})
    time.sleep(0.2)

    print("[3] scan_i2c (tum I2C cihazlari)...")
    send(port, {"cmd": "scan_i2c"})
    msgs = read_lines(port, 1.5)
    scan = None
    for m in msgs:
        if isinstance(m.get("seen"), list) or "i2c_seen" in m:
            scan = m
            break
    # Bazi firmware'ler scan_i2c sonucunu Serial.print ile ham basabilir, JSON dısı
    if scan:
        seen = scan.get("seen") or scan.get("i2c_seen") or []
        print(f"    seen addresses: {seen}  -> {[hex(a) for a in seen]}")
        if 0x70 in seen:
            print("    OK: TCA/PCA mux (0x70) goruluyor")
        else:
            print("    UYARI: 0x70 (mux) goruluyor degil!")
    else:
        print("    scan_i2c yaniti gelmedi (firmware destekliyor mu?)")

    print("[4] enc_snapshot (manuel tek seferlik 4 axis okuma)...")
    send(port, {"cmd": "enc_snapshot"})
    msgs = read_lines(port, 1.5)
    snap = find(msgs, "msg", "enc_snapshot")
    if snap:
        ok = snap.get("ok", [])
        deg = snap.get("deg", [])
        raw = snap.get("raw", [])
        print(f"    ok = {ok}")
        print(f"    deg = {deg}")
        print(f"    raw = {raw}")
    else:
        print("    enc_snapshot yaniti yok (komut tanimli mi?)")

    print("[5] enc_scan (kanal bazli AS5600 tarama)...")
    send(port, {"cmd": "enc_scan"})
    msgs = read_lines(port, 2.0)
    sc = find(msgs, "msg", "enc_scan")
    if sc:
        present = sc.get("present", [])
        print(f"    present (kanal 0..7) = {present}")
        active = [i for i, p in enumerate(present) if p]
        print(f"    Aktif kanallar: {active if active else 'HIC YOK'}")
    else:
        print("    enc_scan yaniti yok")

    print("[6] 1 sn telemetri ornegi - enc_deg ne diyor?")
    tlm = read_lines(port, 1.0)
    enc_samples = [m.get("enc_deg") for m in tlm if isinstance(m.get("enc_deg"), list)]
    if enc_samples:
        print(f"    Telemetri sample: {len(enc_samples)}")
        print(f"    Son enc_deg: {enc_samples[-1]}")
    else:
        print("    Telemetri'de enc_deg yok")

    port.close()
    print("\n=== SONUC YORUMU ===")
    print("  - scan_i2c '0x70 OK + enc=false' -> mux gorulur, AS5600'ler degil")
    print("  - enc_snapshot 'ok=[true,...]' -> donanim hala calisiyor, lockup intermittent")
    print("  - enc_snapshot 'ok=[false,...]' -> AS5600 cevap vermiyor (kablo/guc)")
    print("  - enc_scan kismi aktif -> sadece bazi kanallar olu")


if __name__ == "__main__":
    main()
