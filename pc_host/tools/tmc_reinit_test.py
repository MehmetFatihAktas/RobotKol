"""
J4 setup-zamani UART NACK hipotezini runtime reinit ile test et.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from serial.tools import list_ports

_PC_HOST = Path(__file__).resolve().parent.parent
if str(_PC_HOST) not in sys.path:
    sys.path.insert(0, str(_PC_HOST))

from core.comm.teensy_link import TeensyLink  # noqa: E402


def autodetect() -> str:
    for p in list_ports.comports():
        if p.vid == 0x16C0 and p.pid == 0x0483:
            return p.device
    raise RuntimeError("Teensy bulunamadi.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=None)
    args = parser.parse_args()

    port = args.port or autodetect()
    link = TeensyLink(port, 115200)

    try:
        s0 = link.request({"cmd": "tmc_status"}, timeout=2.0)
        print("BASELINE (boot sonrasi):")
        print(f"  ifcnt:      {s0['ifcnt']}")
        print(f"  drv_status: {[hex(x) for x in s0['drv_status']]}")
        print(f"  online:     {s0['online']}")

        print("\n>>> tmc_reinit gonderiliyor <<<")
        r = link.request({"cmd": "tmc_reinit"}, timeout=2.0)
        print(f"  ifcnt_before: {r['ifcnt_before']}")
        print(f"  ifcnt_after:  {r['ifcnt_after']}")
        print(f"  delta:        {r['delta']}    (her surucu icin AYNI olmali)")

        time.sleep(0.2)
        s1 = link.request({"cmd": "tmc_status"}, timeout=2.0)
        print("\nREINIT SONRASI:")
        print(f"  ifcnt:      {s1['ifcnt']}")
        print(f"  drv_status: {[hex(x) for x in s1['drv_status']]}")
        print(f"  online:     {s1['online']}")

        print("\nYORUM:")
        deltas = r["delta"]
        if len(set(deltas)) == 1:
            print(f"  [OK] Reinit sonrasi 4 surucu de esit yazma kabul etti ({deltas[0]} write)")
            print("       J4'un setup-zamani basarisizligi TIMING idi (VMOT geç stabilize).")
            print("       Simdi sweep dene: motor donerse fix calisti.")
        else:
            ref = max(deltas)
            print(f"  [FAIL] Reinit'te de delta'lar EŞIT DEGIL: {deltas}")
            for i, d in enumerate(deltas):
                if d < ref:
                    print(f"       J{i+1} hala write reddediyor — donanim arizasi kesin (VMOT/lehim).")
    finally:
        link.close()


if __name__ == "__main__":
    main()
