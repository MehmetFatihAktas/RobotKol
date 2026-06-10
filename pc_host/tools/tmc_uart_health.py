"""
TMC2209 UART saglik testi (Windows).

Her surucunun IFCNT (basarili UART write sayaci) kac artiyor olcer.
rms_current() icindeki write sayisi tum sürücüler icin AYNI olmali.
Eger J4'un delta'si J1/J2/J3'ten kucukse → J4 UART write'larini reddediyor.

Kullanim:
  python pc_host\\tmc_uart_health_win.py --port COM5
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


def status(link: TeensyLink) -> dict:
    return link.request({"cmd": "tmc_status"}, timeout=2.0)


def set_current(link: TeensyLink, mAs: list[int]) -> dict:
    return link.request({"cmd": "set_current", "j": mAs}, timeout=2.0)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=None)
    parser.add_argument("--rounds", type=int, default=3)
    args = parser.parse_args()

    port = args.port or autodetect()
    link = TeensyLink(port, 115200)

    try:
        s0 = status(link)
        before = list(s0["ifcnt"])
        print(f"baseline ifcnt: {before}")
        print(f"baseline drv_status: {[hex(x) for x in s0['drv_status']]}")
        print(f"baseline online: {s0['online']}")

        prev = before
        targets = [
            [900, 1000, 1000, 1100],
            [800, 900, 900, 1000],
            [900, 1000, 1000, 1100],
        ]
        for r in range(args.rounds):
            mAs = targets[r % len(targets)]
            ack = set_current(link, mAs)
            time.sleep(0.05)
            sN = status(link)
            now = list(sN["ifcnt"])
            delta = [now[i] - prev[i] for i in range(4)]
            print(f"\nround {r+1}: set_current({mAs})")
            print(f"  ifcnt now:   {now}")
            print(f"  delta this:  {delta}      <- AYNI olmali (her surucude esit)")
            prev = now

        total = [prev[i] - before[i] for i in range(4)]
        print(f"\nTOPLAM delta ({args.rounds} round): {total}")
        print("YORUM:")
        if len(set(total)) == 1:
            print(f"  [OK] 4 surucunun UART write'lari ESIT — UART tarafi saglikli.")
        else:
            ref = max(total)
            for i, t in enumerate(total):
                ratio = t / ref if ref else 0
                marker = "" if ratio >= 0.95 else "  <- UART WRITE FAIL ORANI YUKSEK"
                print(f"  J{i+1}: {t}/{ref} ({ratio:.0%}){marker}")
    finally:
        link.close()


if __name__ == "__main__":
    main()
