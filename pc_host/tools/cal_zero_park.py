"""RobotKOL boot-once encoder zero calibration.

Use this when the arm is physically in the known upright/reference pose.

Important:
- The firmware reads AS5600 encoders once during setup().
- Continuous encoder reads stay disabled because the I2C path can starve the
  stepper loop.
- This script therefore DOES NOT send enc_disable=0.
- For the best snapshot, reset/replug/upload Teensy while the arm is already in
  the reference pose, then run this script.

Usage:
    python pc_host\\cal_zero_park.py --port COM5
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

import serial

_HERE = Path(__file__).resolve().parent
_PC_HOST = _HERE.parent
if str(_PC_HOST) not in sys.path:
    sys.path.insert(0, str(_PC_HOST))

from core.encoder import EncoderCalibration, DEFAULT_CALIBRATION_PATH  # noqa: E402


JOINT_NAMES = ["J1 taban", "J2 omuz", "J3 dirsek", "J4 bilek"]


def send_line(port: serial.Serial, payload: dict) -> None:
    port.write((json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8"))


def read_json_line(port: serial.Serial) -> dict | None:
    try:
        raw = port.readline()
    except Exception:
        return None
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8", errors="ignore").strip())
    except json.JSONDecodeError:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Snapshot boot encoder readings as reference zero.")
    ap.add_argument("--port", default="COM5")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--seconds", type=float, default=2.5)
    ap.add_argument("--allow-zero", action="store_true", help="Allow saving all-zero enc_deg values.")
    args = ap.parse_args()

    print()
    print("=== RobotKOL boot-once zero calibration ===")
    print()
    print("Robot DIK / REFERANS pozda olmali.")
    print("En iyi sonuc icin Teensy bu pozdayken resetlenmis/yeni upload edilmis olmali.")
    print("Bu script encoder loop'unu ACMAZ; sadece boot snapshot enc_deg okur.")
    print()

    port = serial.Serial(args.port, args.baud, timeout=0.25)
    time.sleep(0.6)
    port.reset_input_buffer()

    # Keep motors and continuous encoder reads disabled.
    send_line(port, {"cmd": "en", "on": 0})
    time.sleep(0.1)
    send_line(port, {"cmd": "enc_disable", "on": 1})
    time.sleep(0.1)
    send_line(port, {"cmd": "ping"})

    samples: list[list[float]] = [[] for _ in range(4)]
    ack_seen: list[str] = []
    t0 = time.monotonic()
    while time.monotonic() - t0 < args.seconds:
        msg = read_json_line(port)
        if not msg:
            continue
        if msg.get("ack") is True and isinstance(msg.get("msg"), str):
            ack_seen.append(str(msg["msg"]))
        enc = msg.get("enc_deg")
        if isinstance(enc, list) and len(enc) >= 4:
            for i in range(4):
                samples[i].append(float(enc[i]))

    port.close()

    if any(len(s) == 0 for s in samples):
        print("!! HATA: Telemetri enc_deg gelmedi.")
        print(f"   Ack'ler: {ack_seen}")
        print(f"   Sample sayilari: {[len(s) for s in samples]}")
        print("   Teensy firmware boot-once surumu yuklu mu, COM dogru mu kontrol et.")
        return 1

    means = [statistics.mean(s) for s in samples]
    stds = [statistics.stdev(s) if len(s) > 1 else 0.0 for s in samples]
    mins = [min(s) for s in samples]
    maxs = [max(s) for s in samples]

    print(f"Ack'ler: {ack_seen}")
    print(f"Sample sayilari: {[len(s) for s in samples]}")
    print()
    print(f"{'Axis':<14} {'Zero enc_deg':>12} {'Std-dev':>10} {'Min':>10} {'Max':>10}")
    print("-" * 60)
    for i, name in enumerate(JOINT_NAMES):
        print(f"{name:<14} {means[i]:12.3f} {stds[i]:10.4f} {mins[i]:10.3f} {maxs[i]:10.3f}")

    if not args.allow_zero and all(abs(v) < 0.001 for v in means):
        print()
        print("!! HATA: Tum encoder zero degeri 0 gorunuyor.")
        print("   Bu buyuk ihtimalle boot snapshot alinmadi veya I2C hic okumadi.")
        print("   Robot referans pozdayken Teensy reset/upload yapip tekrar dene.")
        return 2

    cal = EncoderCalibration(
        raw_zero_deg=tuple(float(v) % 360.0 for v in means[:4]),
        gearbox_ratio=28.4,
        error_threshold_deg=3.0,
        enabled=True,
        notes=f"Boot-once reference snapshot {time.strftime('%Y-%m-%d %H:%M')}",
    )
    saved = cal.save(DEFAULT_CALIBRATION_PATH)

    print()
    print(f"++ Yazildi: {saved}")
    print(f"   raw_zero_deg = {[round(v, 4) for v in cal.raw_zero_deg]}")
    print("   enabled      = True")
    print()
    print("Bundan sonra manual bridge acilista enc_deg snapshot ile set_pos gonderecek.")
    print("Not: AS5600 single-turn oldugu icin bu boot-once homing en guvenli sekilde")
    print("referans poza yakin acilislar icindir; tam multi-turn absolute homing degildir.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
