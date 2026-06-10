"""
RobotKOL - Tek-shot diag/scan dokumu (Windows).

Kullanim:
  python pc_host\\diag_dump_win.py --port COM5
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from serial.tools import list_ports

_PC_HOST = Path(__file__).resolve().parent.parent
if str(_PC_HOST) not in sys.path:
    sys.path.insert(0, str(_PC_HOST))

from core.comm.teensy_link import TeensyLink  # noqa: E402


def autodetect_teensy_port() -> str:
    for port in list_ports.comports():
        if port.vid == 0x16C0 and port.pid == 0x0483:
            return port.device
    raise RuntimeError("Teensy COM port bulunamadi.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=None)
    args = parser.parse_args()

    port = args.port or autodetect_teensy_port()
    print(f"Teensy port: {port}")
    link = TeensyLink(port, 115200)

    try:
        for cmd in ("ping", "tmc_status", "scan_i2c", "diag"):
            print(f"\n=== {cmd} ===")
            try:
                resp = link.request({"cmd": cmd}, timeout=3.0)
                print(json.dumps(resp, indent=2, ensure_ascii=False))
            except TimeoutError as exc:
                print(f"TIMEOUT: {exc}")
    finally:
        link.close()


if __name__ == "__main__":
    main()
