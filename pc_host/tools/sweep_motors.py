"""
RobotKOL — 4 Motor Sira Sweep Testi (Windows)
=============================================
Her motoru sirasiyla 0 -> +20 -> -20 -> 0 derece hareket ettirir.
Hareket sirasinda firmware'in 500 ms cmd-timeout'unu kapatmamak icin
200 ms'de bir komut tekrarlanir. Her durakta hedef vs encoder farki yazdirilir.

Kullanim:
  cd C:\\Users\\mehme\\Desktop\\RobotKOL
  .\\pc_host\\setup_manual_env_win.ps1   # ilk kurulumdan sonra gerek yok
  python pc_host\\sweep_motors_win.py --port COM5

Bayraklar:
  --joints 1,2,3,4   sadece secili eklemleri test et (ornek: --joints 4)
  --amp 20           sweep genligi (derece)
  --speed 25         derece/saniye
  --accel 50         derece/saniye^2
  --dwell 2.5        her durakta bekleme (saniye)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from serial.tools import list_ports

_PC_HOST = Path(__file__).resolve().parent.parent
if str(_PC_HOST) not in sys.path:
    sys.path.insert(0, str(_PC_HOST))

from core.comm.teensy_link import TeensyLink  # noqa: E402


def autodetect_teensy_port() -> str:
    for port in list_ports.comports():
        if port.vid == 0x16C0 and port.pid == 0x0483:
            return port.device
    for port in list_ports.comports():
        if "USB Serial Device" in (port.description or ""):
            return port.device
    raise RuntimeError("Teensy COM port bulunamadi.")


def parse_joints(spec: str) -> list[int]:
    out: list[int] = []
    for tok in spec.split(","):
        tok = tok.strip()
        if not tok:
            continue
        n = int(tok)
        if not 1 <= n <= 4:
            raise ValueError(f"Eklem 1..4 arasi olmali: {n}")
        out.append(n - 1)
    if not out:
        raise ValueError("En az bir eklem secilmeli.")
    return out


def fmt_list(values: Any, ndigits: int = 1) -> str:
    if not values:
        return "?"
    return "[" + ", ".join(f"{float(v):+.{ndigits}f}" for v in values) + "]"


def hold_target(
    link: TeensyLink,
    targets: list[float],
    speed: float,
    accel: float,
    seconds: float,
) -> dict[str, Any] | None:
    """move_deg gonder, sure boyunca 200 ms'de bir tekrarla."""
    payload = {
        "cmd": "move_deg",
        "j": [round(v, 2) for v in targets],
        "v": speed,
        "a": accel,
    }
    link.send(payload)
    deadline = time.monotonic() + seconds
    last_keepalive = time.monotonic()
    while time.monotonic() < deadline:
        if time.monotonic() - last_keepalive > 0.2:
            link.send(payload)
            last_keepalive = time.monotonic()
        time.sleep(0.02)
    return link.latest_telemetry


def report(label: str, target: list[float], tlm: dict[str, Any] | None) -> None:
    if tlm is None:
        print(f"  [{label}] hedef={fmt_list(target)} | TELEMETRI YOK")
        return
    joint = tlm.get("joint_deg", [])
    enc = tlm.get("enc_deg", [])
    print(
        f"  [{label}] hedef={fmt_list(target)} "
        f"joint={fmt_list(joint)} enc={fmt_list(enc)} en={tlm.get('en')}"
    )


def sweep_joint(
    link: TeensyLink,
    joint_idx: int,
    amp: float,
    speed: float,
    accel: float,
    dwell: float,
) -> None:
    print(f"\n=== J{joint_idx + 1} sweep ===")
    targets = [0.0, 0.0, 0.0, 0.0]
    waypoints: list[tuple[str, float]] = [
        ("ZERO", 0.0),
        (f"+{amp:g}", +amp),
        (f"-{amp:g}", -amp),
        ("ZERO", 0.0),
    ]
    for label, value in waypoints:
        targets[joint_idx] = value
        tlm = hold_target(link, targets, speed, accel, dwell)
        report(label, targets, tlm)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=None)
    parser.add_argument("--joints", default="1,2,3,4")
    parser.add_argument("--amp", type=float, default=20.0)
    parser.add_argument("--speed", type=float, default=25.0)
    parser.add_argument("--accel", type=float, default=50.0)
    parser.add_argument("--dwell", type=float, default=2.5)
    parser.add_argument(
        "--no-encoder",
        action="store_true",
        help="I2C tikanikligi tanisi: telemetri encoder okumalarini kapat",
    )
    args = parser.parse_args()

    joint_indices = parse_joints(args.joints)

    port = args.port or autodetect_teensy_port()
    print(f"Teensy port: {port}")
    link = TeensyLink(port, 115200)

    try:
        pong = link.request({"cmd": "ping"})
        print("ping ->", json.dumps(pong, ensure_ascii=False))

        # Onceki seansin fazlaligi varsa temizle
        link.send({"cmd": "stop"})
        link.send({"cmd": "en", "on": 0})
        time.sleep(0.2)

        if args.no_encoder:
            print("enc_disable -> ON (I2C bypass)")
            link.request({"cmd": "enc_disable", "on": 1})

        # Mevcut konumu sifirla, encoder okumasini referans bekle
        link.request({"cmd": "home"})
        time.sleep(0.3)

        # Enable
        link.request({"cmd": "en", "on": 1})
        # Enable den move arasi cmd bosluga dusmesin diye hemen 0 hold
        zero = [0.0, 0.0, 0.0, 0.0]
        hold_target(link, zero, args.speed, args.accel, 0.5)
        report("READY", zero, link.latest_telemetry)

        for idx in joint_indices:
            sweep_joint(link, idx, args.amp, args.speed, args.accel, args.dwell)

        # Bitir
        hold_target(link, zero, args.speed, args.accel, 0.3)
        link.send({"cmd": "stop"})
        link.send({"cmd": "en", "on": 0})
        print("\nTamam: tum eklemler 0'a dondu, motorlar serbest birakildi.")
    except KeyboardInterrupt:
        print("\nKesildi, motorlar serbest birakiliyor...")
    finally:
        try:
            link.send({"cmd": "stop"})
            link.send({"cmd": "en", "on": 0})
        except Exception:
            pass
        link.close()


if __name__ == "__main__":
    main()
