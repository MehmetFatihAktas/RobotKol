"""
Xbox controller ham eksen + dugme degerlerini canli yazdirir.
Mapping debugu icin. Teensy gerekmez, sadece controller bagli olsun.

Kullanim:
  python pc_host\\xbox_axis_probe.py
"""
from __future__ import annotations
import sys
import time
import pygame


def main() -> None:
    pygame.init()
    pygame.joystick.init()
    n = pygame.joystick.get_count()
    if n == 0:
        print("HATA: Controller bulunamadi.")
        sys.exit(1)
    js = pygame.joystick.Joystick(0)
    js.init()
    print(f"Controller: {js.get_name()}")
    print(f"Axes: {js.get_numaxes()} | Buttons: {js.get_numbuttons()} | Hats: {js.get_numhats()}")
    print("Hareketleri yap, cikti gor. Ctrl+C ile cik.")
    print("=" * 70)

    while True:
        pygame.event.pump()
        axes = [round(js.get_axis(i), 2) for i in range(js.get_numaxes())]
        btns = [js.get_button(i) for i in range(js.get_numbuttons())]
        hat = js.get_hat(0) if js.get_numhats() > 0 else (0, 0)
        pressed = [i for i, v in enumerate(btns) if v]
        line = f"axes={axes} | hat={hat} | basili_dugmeler={pressed}"
        # Asagi yazip ust satiri silmek yerine surekli yeni satir, anlasilir kalsin
        print(line)
        time.sleep(0.15)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nBitti.")
