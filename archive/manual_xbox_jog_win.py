"""
RobotKOL — Basit Jog Modu (Windows)
====================================
Stick mapping derdi olmadan, sadece dugme/D-pad ile her ekleme +/- 5 derece
gonderir. Motorlarin fiziksel olarak donup donmedigini ispatlamak icin.

Kullanim:
  cd C:\\Users\\mehme\\Desktop\\RobotKOL
  .\\pc_host\\setup_manual_env_win.ps1
  python pc_host\\manual_xbox_jog_win.py --port COM5

Tuslar:
  A              -> enable / hold
  B              -> stop + disable
  Start          -> home (mevcut pozisyon = 0)
  D-pad yukari   -> J1 +5
  D-pad asagi    -> J1 -5
  D-pad sol      -> J2 +5
  D-pad sag      -> J2 -5
  Y              -> J3 +5
  X              -> J3 -5
  RB             -> J4 +5
  LB             -> J4 -5
  RT (cek)       -> Gripper +5
  LT (cek)       -> Gripper -5
  Back/Select    -> Wrist (servo) -5
  RStick click   -> Wrist (servo) +5

Her tusa BIR KEZ bastiginda hedef 5 derece artar/azalir, surekli komut gonderilir.
Her komut konsola yazilir, hareketi anlik gormek icin.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Any

import pygame
from serial.tools import list_ports

from teensy_link import TeensyLink


JOG_DEG = 5.0
SPEED_DEG_S = 25.0
ACCEL_DEG_S2 = 50.0
JOINT_LIMITS = [(-180.0, 180.0), (-60.0, 45.0), (-45.0, 15.0), (-110.0, 110.0)]
OVERRIDE_JOINT_LIMITS = [(-180.0, 180.0), (-180.0, 180.0), (-180.0, 180.0), (-110.0, 110.0)]
SERVO_LIMITS_BY_INDEX = [(75, 105), (30, 150)]  # [gripper, wrist]
TICK_HZ = 30.0


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def autodetect_teensy_port() -> str:
    for port in list_ports.comports():
        if port.vid == 0x16C0 and port.pid == 0x0483:
            return port.device
    for port in list_ports.comports():
        if "USB Serial Device" in (port.description or ""):
            return port.device
    raise RuntimeError("Teensy COM port bulunamadi.")


class JogController:
    def __init__(self, link: TeensyLink, js: pygame.joystick.Joystick):
        self.link = link
        self.js = js
        self.targets = [0.0, 0.0, 0.0, 0.0]
        self.servos = [90, 90]  # [gripper, wrist]
        self.enabled = False
        self.prev_buttons: dict[int, bool] = {}
        self.prev_hat: tuple[int, int] = (0, 0)
        self.prev_trigger: dict[str, bool] = {"lt": False, "rt": False}
        self.limit_override = False

    def active_joint_limits(self) -> list[tuple[float, float]]:
        return OVERRIDE_JOINT_LIMITS if self.limit_override else JOINT_LIMITS

    def toggle_limit_override(self) -> None:
        self.limit_override = not self.limit_override
        limits = self.active_joint_limits()
        mode = "ACIK" if self.limit_override else "KAPALI"
        print(f"  [LIMIT MODE] aci siniri kaldirma modu {mode} | J2={limits[1]} J3={limits[2]}")

    def _btn_edge(self, idx: int) -> bool:
        if idx >= self.js.get_numbuttons():
            return False
        cur = bool(self.js.get_button(idx))
        prev = self.prev_buttons.get(idx, False)
        self.prev_buttons[idx] = cur
        return cur and not prev

    def _btn_held(self, idx: int) -> bool:
        if idx >= self.js.get_numbuttons():
            return False
        return bool(self.js.get_button(idx))

    def _hat_edge(self) -> tuple[int, int]:
        if self.js.get_numhats() == 0:
            return (0, 0)
        cur = self.js.get_hat(0)
        prev = self.prev_hat
        self.prev_hat = cur
        # Only fire on transition from 0 → ±1
        dx = cur[0] if cur[0] != 0 and prev[0] == 0 else 0
        dy = cur[1] if cur[1] != 0 and prev[1] == 0 else 0
        return (dx, dy)

    def _trigger_edge(self, axis_idx: int, name: str) -> bool:
        if axis_idx >= self.js.get_numaxes():
            return False
        raw = float(self.js.get_axis(axis_idx))
        # Normalize -1..1 to 0..1
        norm = (raw + 1.0) / 2.0 if raw < 0 else raw
        active = norm > 0.5
        prev = self.prev_trigger.get(name, False)
        self.prev_trigger[name] = active
        return active and not prev

    def jog_joint(self, idx: int, delta: float) -> None:
        lo, hi = self.active_joint_limits()[idx]
        new_target = clamp(self.targets[idx] + delta, lo, hi)
        if new_target == self.targets[idx]:
            print(f"  [LIMIT] J{idx+1} sinirinda, {self.targets[idx]:.1f} -> {new_target:.1f} engellendi")
            return
        self.targets[idx] = new_target
        cmd = {
            "cmd": "move_deg",
            "j": [round(v, 2) for v in self.targets],
            "v": SPEED_DEG_S,
            "a": ACCEL_DEG_S2,
        }
        self.link.send(cmd)
        print(f"  [JOG] J{idx+1} {delta:+.1f} -> hedef {self.targets[idx]:+.1f} | gonderildi: {cmd}")

    def jog_servo(self, idx: int, delta: int) -> None:
        new = clamp(self.servos[idx] + delta, *SERVO_LIMITS_BY_INDEX[idx])
        if new == self.servos[idx]:
            return
        self.servos[idx] = int(new)
        self.link.send({"cmd": "servo", "s": self.servos})
        name = "GRIPPER" if idx == 0 else "WRIST"
        print(f"  [SERVO] {name} {delta:+d} -> {self.servos[idx]}")

    def enable(self) -> None:
        if self.enabled:
            return
        self.link.send({"cmd": "en", "on": 1})
        self.enabled = True
        print("  [EN] motor enabled")

    def disable(self) -> None:
        if not self.enabled:
            return
        self.link.send({"cmd": "stop"})
        self.link.send({"cmd": "en", "on": 0})
        self.enabled = False
        print("  [EN] motor disabled")

    def home(self) -> None:
        self.link.send({"cmd": "home"})
        self.targets = [0.0, 0.0, 0.0, 0.0]
        print("  [HOME] hedefler sifirlandi")

    def keepalive(self) -> None:
        # Firmware'de cmd_age_ms > 500 olunca motorlar serbest birakiliyor.
        # Enable iken her 200ms'de move_deg tekrarla ki en kapanmasin.
        if not self.enabled:
            return
        self.link.send({
            "cmd": "move_deg",
            "j": [round(v, 2) for v in self.targets],
            "v": SPEED_DEG_S,
            "a": ACCEL_DEG_S2,
        })

    def run(self) -> None:
        print("=" * 60)
        print("JOG MODU AKTIF")
        print("A -> enable/hold | B -> disable | Start -> home")
        print("Back/Select     -> J2/J3 limit override on/off")
        print("D-pad UP/DOWN  -> J1 +/-5")
        print("D-pad LEFT/RIGHT -> J2 +/-5")
        print("Y / X          -> J3 +/-5")
        print("RB / LB        -> J4 +/-5")
        print("RT / LT (cek)  -> Gripper +/-5")
        print("=" * 60)
        print(f"Joystick: {self.js.get_name()}")
        print(f"Axes: {self.js.get_numaxes()} | Buttons: {self.js.get_numbuttons()} | Hats: {self.js.get_numhats()}")
        print()

        last_keepalive = time.monotonic()
        last_telemetry_print = time.monotonic()

        while True:
            pygame.event.pump()

            # A = enable and keep holding until B/stop
            if self._btn_edge(0) and not self.enabled:
                self.enable()

            # B = stop + disable
            if self._btn_edge(1):
                self.disable()

            # Start = home (button 7)
            if self._btn_edge(7):
                self.home()

            if self._btn_edge(6):
                self.toggle_limit_override()

            if self.enabled:
                # D-pad jog
                dx, dy = self._hat_edge()
                if dy > 0:
                    self.jog_joint(0, +JOG_DEG)
                elif dy < 0:
                    self.jog_joint(0, -JOG_DEG)
                if dx > 0:
                    self.jog_joint(1, -JOG_DEG)
                elif dx < 0:
                    self.jog_joint(1, +JOG_DEG)

                # Y (3) / X (2) -> J3
                if self._btn_edge(3):
                    self.jog_joint(2, +JOG_DEG)
                if self._btn_edge(2):
                    self.jog_joint(2, -JOG_DEG)

                # RB (5) / LB (4) -> J4
                if self._btn_edge(5):
                    self.jog_joint(3, +JOG_DEG)
                if self._btn_edge(4):
                    self.jog_joint(3, -JOG_DEG)

                # RT / LT -> gripper (axes 5 / 4 on XInput)
                if self._trigger_edge(5, "rt"):
                    self.jog_servo(0, +5)
                if self._trigger_edge(4, "lt"):
                    self.jog_servo(0, -5)

            # Keepalive (firmware 500ms timeout var)
            now = time.monotonic()
            if self.enabled and (now - last_keepalive > 0.2):
                self.keepalive()
                last_keepalive = now

            # Telemetri print (1 saniyede bir)
            if now - last_telemetry_print > 1.0:
                tlm = self.link.latest_telemetry
                if tlm:
                    enc = [round(float(v), 1) for v in tlm.get("enc_deg", [])]
                    joint = [round(float(v), 1) for v in tlm.get("joint_deg", [])]
                    print(f"  [TLM] target={[round(v,1) for v in self.targets]} joint={joint} enc={enc} en={tlm.get('en')}")
                last_telemetry_print = now

            time.sleep(1.0 / TICK_HZ)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=None)
    parser.add_argument("--joystick-index", type=int, default=0)
    args = parser.parse_args()

    port = args.port or autodetect_teensy_port()
    print(f"Teensy port: {port}")
    link = TeensyLink(port, 115200)

    pygame.init()
    pygame.joystick.init()

    if pygame.joystick.get_count() == 0:
        print("HATA: Xbox controller bulunamadi. Bluetooth eslesik mi?")
        sys.exit(1)

    js = pygame.joystick.Joystick(args.joystick_index)
    js.init()

    print(json.dumps(link.request({"cmd": "ping"}), ensure_ascii=False))

    try:
        JogController(link, js).run()
    except KeyboardInterrupt:
        print("\nCikiliyor...")
    finally:
        try:
            link.send({"cmd": "stop"})
            link.send({"cmd": "en", "on": 0})
        except Exception:
            pass
        link.close()
        pygame.quit()


if __name__ == "__main__":
    main()
