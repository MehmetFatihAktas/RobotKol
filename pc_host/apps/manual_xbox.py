from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import pygame
from serial.tools import list_ports

# pc_host paketini sys.path'e ekle (core/ mutlak import icin)
_PC_HOST = Path(__file__).resolve().parent.parent  # pc_host/
if str(_PC_HOST) not in sys.path:
    sys.path.insert(0, str(_PC_HOST))

from core.comm.teensy_link import TeensyLink  # noqa: E402

# Optional FK + workspace safety. Bulunamazsa bridge yine calisir, reach/workspace check pasif.
try:
    from core.kinematics.forward import ArmGeometry, WorkspaceLimits, pose_safety_report  # noqa: E402
    _SAFETY_AVAILABLE = True
except Exception as _exc:
    print(f"[bridge] kinematics import basarisiz, reach safety pasif: {_exc}")
    _SAFETY_AVAILABLE = False

# Optional encoder watchdog (encoder.py). Bulunamazsa stall detection pasif.
try:
    from core.encoder import (  # noqa: E402
        EncoderCalibration,
        DEFAULT_CALIBRATION_PATH,
        joint_deg_from_motor_enc,
        watchdog_check,
    )
    _ENC_WATCHDOG_AVAILABLE = True
except Exception as _exc:
    print(f"[bridge] encoder import basarisiz, stall detection pasif: {_exc}")
    _ENC_WATCHDOG_AVAILABLE = False


DEFAULT_PROFILE: dict[str, Any] = {
    "serial_port": "",
    "baudrate": 115200,
    "tick_hz": 20.0,
    "deadzone": 0.22,
    "axis_response_power": 1.8,
    "trigger_deadzone": 0.25,
    "encoder_disabled_on_start": True,
    "startup_current_mA": [1200, 1350, 1500, 1400],
    "joint_max_speed_deg_s": [5.0, 4.0, 1.5, 5.0],
    "joint_limits_deg": [[-180.0, 180.0], [-60.0, 45.0], [-45.0, 15.0], [-110.0, 110.0]],
    "joint_limit_override": {
        "enabled_on_start": False,
        "joint_limits_deg": [[-180.0, 180.0], [-180.0, 180.0], [-180.0, 180.0], [-110.0, 110.0]],
    },
    "servo_step_deg_s": {"wrist": 0.0, "gripper": 25.0},
    "servo_enabled": {"wrist": False, "gripper": True},
    "servo_limits_deg": {"wrist": [80.0, 100.0], "gripper": [75.0, 105.0]},
    "command_speed_deg_s": 4.0,
    "command_accel_deg_s2": 6.0,
    "j3_command_speed_deg_s": 2.0,
    "j3_command_accel_deg_s2": 3.0,
    "invert_axes": {"j1": False, "j2": True, "j3": True, "j4": False},
    "mapping": {
        "axes": {"j1": 0, "j2": 1, "j4": 2, "j3": 3, "lt": 4, "rt": 5},
        "buttons": {
            "deadman_a": 0,
            "stop_b": 1,
            "wrist_lb": 4,
            "wrist_rb": 5,
            "limit_override_back": 6,
            "home_start": 7,
        },
    },
    "print_telemetry_hz": 2.0,
}


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def load_profile(path: Path | None) -> dict[str, Any]:
    profile = json.loads(json.dumps(DEFAULT_PROFILE))
    if path is None:
        return profile
    with path.open("r", encoding="utf-8") as fh:
        custom = json.load(fh)
    for key, value in custom.items():
        if isinstance(value, dict) and isinstance(profile.get(key), dict):
            profile[key].update(value)
        else:
            profile[key] = value
    return profile


def normalize_trigger(raw: float) -> float:
    # XInput/DirectInput farki icin her iki araligi da kabul et
    if raw < 0.0:
        return clamp((raw + 1.0) / 2.0, 0.0, 1.0)
    return clamp(raw, 0.0, 1.0)


def autodetect_teensy_port() -> str:
    for port in list_ports.comports():
        if port.vid == 0x16C0 and port.pid == 0x0483:
            return port.device
    for port in list_ports.comports():
        if "USB Serial Device" in (port.description or ""):
            return port.device
    raise RuntimeError("Teensy COM port bulunamadi.")


def select_joystick(index: int = 0) -> pygame.joystick.Joystick:
    pygame.joystick.init()
    count = pygame.joystick.get_count()
    if count == 0:
        raise RuntimeError("Xbox controller bulunamadi.")
    if index >= count:
        raise RuntimeError(f"Istenen joystick index'i yok: {index}, mevcut: {count}")
    js = pygame.joystick.Joystick(index)
    js.init()
    return js


def request_with_retry(
    link: TeensyLink,
    payload: dict[str, Any],
    *,
    tries: int = 5,
    timeout: float = 1.5,
    delay_s: float = 0.5,
) -> dict[str, Any]:
    last_error: Exception | None = None
    for _ in range(tries):
        try:
            return link.request(payload, timeout=timeout)
        except Exception as exc:
            last_error = exc
            time.sleep(delay_s)
    raise TimeoutError(f"Teensy command failed after retries: {payload!r}") from last_error


def optional_request(
    link: TeensyLink,
    payload: dict[str, Any],
    label: str,
    *,
    tries: int = 2,
    timeout: float = 1.0,
    delay_s: float = 0.3,
) -> dict[str, Any] | None:
    try:
        return request_with_retry(link, payload, tries=tries, timeout=timeout, delay_s=delay_s)
    except Exception as exc:
        print(f"[WARN] {label} atlandi: {exc}")
        return None


class WindowsXboxBridge:
    def __init__(self, profile: dict[str, Any], joystick: pygame.joystick.Joystick, link: TeensyLink):
        self.profile = profile
        self.js = joystick
        self.link = link
        self.motion_enabled = False
        self.targets_deg = [0.0, 0.0, 0.0, 0.0]
        self.servos = [90.0, 90.0]  # [gripper, wrist]
        self.prev_buttons: dict[int, bool] = {}
        self.last_print = 0.0
        self.last_tick = time.monotonic()
        self.last_hold = 0.0
        self.motion_active = False
        self.prev_joint_active = [False, False, False, False]
        self.prev_servo_active = [False, False]  # [gripper/servo1, wrist/servo2]
        override_cfg = self.profile.get("joint_limit_override", {})
        self.limit_override_enabled = bool(override_cfg.get("enabled_on_start", False))
        self._encoder_cal = EncoderCalibration.load(DEFAULT_CALIBRATION_PATH) if _ENC_WATCHDOG_AVAILABLE else None
        self._watchdog_enabled = (
            _ENC_WATCHDOG_AVAILABLE
            and self._encoder_cal is not None
            and self._encoder_cal.enabled
            and not bool(self.profile.get("encoder_disabled_on_start", False))
        )
        self._boot_once_home_applied = False
        mapping_axes = self.profile["mapping"]["axes"]
        self.centered_axes = {
            int(mapping_axes["j1"]),
            int(mapping_axes["j2"]),
            int(mapping_axes["j3"]),
            int(mapping_axes["j4"]),
        }
        self.axis_zero = self._capture_axis_zero()
        self._sync_targets_from_telemetry()

        # FK + workspace safety (max_radial_reach_mm + floor + camera bounds)
        self._safety_geom = ArmGeometry() if _SAFETY_AVAILABLE else None
        self._safety_limits = WorkspaceLimits() if _SAFETY_AVAILABLE else None
        self._last_safety_print = 0.0

        # Encoder watchdog / boot-once calibration status
        if _ENC_WATCHDOG_AVAILABLE and self._encoder_cal is not None:
            if self._watchdog_enabled:
                print(f"[bridge] Encoder watchdog AKTIF "
                      f"(esik {self._encoder_cal.error_threshold_deg}°, "
                      f"raw_zero={[round(v,1) for v in self._encoder_cal.raw_zero_deg]})")
            elif self._encoder_cal.enabled:
                print("[bridge] Encoder cal AKTIF, watchdog PASIF (boot-once/open-loop mod)")
            else:
                print("[bridge] Encoder cal kaydi var ama disabled — cal_zero ile aktive et")
        self._last_stall_print = 0.0
        self._stall_cooldown_until = [0.0, 0.0, 0.0, 0.0]   # her axis için "yasak" timestamp
        self._stall_count = [0, 0, 0, 0]
        self._stall_avoidance_deg = 1.5   # stall sonrası geri çekilme miktarı

    def _candidate_safe(self, axis_idx: int, candidate_value: float) -> bool:
        """Bu axis için yeni candidate uygulanabilir mi?
        Sadece STALL COOLDOWN kontrol eder.
        Workspace/reach/box check'leri kullanıcı talebiyle kapatıldı.
        Tek aktif koruma: adaptif stall detection (encoder watchdog)."""
        if time.monotonic() < self._stall_cooldown_until[axis_idx]:
            return False
        return True

    def _check_stall_and_recover(self) -> None:
        """Encoder-step farkını izle, motor zorlandıysa otonom geri çekil.

        Stall tespit edilince:
        1. Hedefi gerçek encoder pozisyonuna (+ küçük geri çekilme) resetle
        2. O axis için 2 saniye cooldown (yeni stick komutu kabul edilmez)
        3. Sürekli stall yaşanırsa cooldown uzar (öğrenme)
        """
        if (not self._watchdog_enabled
                or self._encoder_cal is None
                or not self._encoder_cal.enabled):
            return
        tlm = self.link.latest_telemetry
        if not tlm:
            return
        joint_step = tlm.get("joint_deg") or []
        enc_motor  = tlm.get("enc_deg") or []
        if len(joint_step) < 4 or len(enc_motor) < 4:
            return

        report = watchdog_check(joint_step, enc_motor, self._encoder_cal)
        if report.is_safe:
            return

        now = time.monotonic()
        names = ["J1", "J2", "J3", "J4"]
        recovered_axes = []
        for idx in report.fault_joints:
            # Gerçek encoder pozisyonunu hesap (joint açı cinsi)
            actual_joint = joint_deg_from_motor_enc(
                enc_motor[idx],
                self._encoder_cal.raw_zero_deg[idx],
                self._encoder_cal.gearbox_ratio,
            )
            # Komut yönüne göre küçük geri çekilme (zorlanma yönünden uzaklaş)
            err = report.q_err_deg[idx]
            backoff_sign = -1.0 if err > 0 else 1.0
            new_target = actual_joint + backoff_sign * self._stall_avoidance_deg
            # Soft limit içinde kal
            lo, hi = [float(v) for v in self._active_joint_limits()[idx]]
            new_target = clamp(new_target, lo, hi)
            self.targets_deg[idx] = new_target

            self._stall_count[idx] += 1
            # Dinamik cooldown: ne kadar çok stall, o kadar uzun bekle (max 8 sn)
            base_cooldown = 2.0
            extra = min(6.0, 0.5 * (self._stall_count[idx] - 1))
            self._stall_cooldown_until[idx] = now + base_cooldown + extra
            recovered_axes.append((names[idx], err, new_target, base_cooldown + extra))

        # Rate-limited uyarı
        if now - self._last_stall_print > 0.5:
            self._last_stall_print = now
            print()
            for name, err, new_tgt, cd in recovered_axes:
                print(f"[STALL] {name} zorlandi: q_err={err:+.1f}°  "
                      f"hedef -> {new_tgt:+.1f}°  cooldown={cd:.1f}s  "
                      f"(toplam stall sayisi: {self._stall_count[names.index(name)]})")

        # Komutu hemen yolla — Teensy'nin bu yeni hedefi alması için
        self.link.send({
            "cmd": "move_deg",
            "j": [round(v, 3) for v in self.targets_deg],
            "v": float(self.profile["command_speed_deg_s"]) * 0.5,  # geri çekilirken yavaş
            "a": float(self.profile["command_accel_deg_s2"]) * 0.5,
        })

    def _notify_reach_block(self, axis_idx: int, candidate: float) -> None:
        """Reach blok mesajını rate-limited yazdır."""
        now = time.monotonic()
        if now - self._last_safety_print < 0.5:
            return
        self._last_safety_print = now
        names = ["J1", "J2", "J3", "J4"]
        probe = list(self.targets_deg)
        probe[axis_idx] = candidate
        angles = tuple(probe) + (0.0, 0.0)
        report = pose_safety_report(angles, self._safety_geom, self._safety_limits)
        print(f"\n[REACH BLOCK] {names[axis_idx]}={candidate:.1f} reddedildi: "
              f"{', '.join(report.violations[:2])}")

    def _active_joint_limits(self) -> list[list[float]]:
        if self.limit_override_enabled:
            override_cfg = self.profile.get("joint_limit_override", {})
            return override_cfg.get("joint_limits_deg", self.profile["joint_limits_deg"])
        return self.profile["joint_limits_deg"]

    def _clamp_targets_to_active_limits(self) -> bool:
        changed = False
        for idx, value in enumerate(self.targets_deg):
            lo, hi = self._active_joint_limits()[idx]
            clipped = clamp(value, float(lo), float(hi))
            if clipped != value:
                changed = True
            self.targets_deg[idx] = clipped
        return changed

    def _limited_target_after_delta(self, idx: int, delta: float) -> float:
        current = self.targets_deg[idx]
        lo, hi = self._active_joint_limits()[idx]
        lo = float(lo)
        hi = float(hi)
        if self.limit_override_enabled:
            return clamp(current + delta, lo, hi)
        if current < lo:
            return current + delta if delta > 0.0 else current
        if current > hi:
            return current + delta if delta < 0.0 else current
        return clamp(current + delta, lo, hi)

    def _toggle_limit_override(self) -> None:
        self.limit_override_enabled = not self.limit_override_enabled
        clipped = self._clamp_targets_to_active_limits()
        mode = "ACIK" if self.limit_override_enabled else "KAPALI"
        limits = self._active_joint_limits()
        print(
            "[LIMIT MODE] Aci siniri kaldirma modu "
            f"{mode}. J2={limits[1]}, J3={limits[2]}"
        )
        if clipped:
            print("[LIMIT MODE] Hedefler aktif limite gore kirpildi; stick vermeden yeni hareket gonderilmez.")

    def _sync_targets_from_telemetry(self, timeout_s: float = 1.2) -> None:
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            tlm = self.link.latest_telemetry
            if tlm and isinstance(tlm.get("joint_deg"), list) and len(tlm["joint_deg"]) >= 4:
                if self._apply_boot_once_home(tlm):
                    return
                # On startup, trust the real/current Teensy position. Clamping this
                # value can create a bad jump when the arm is physically outside
                # the current soft-limit profile.
                self.targets_deg = [float(v) for v in tlm["joint_deg"][:4]]
                print(f"Synced targets from Teensy telemetry: {[round(v, 2) for v in self.targets_deg]}")
                return
            time.sleep(0.05)
        print("UYARI: Teensy telemetry okunamadi; hedefler 0,0,0,0 ile basliyor.")

    def _apply_boot_once_home(self, tlm: dict[str, Any]) -> bool:
        if self._boot_once_home_applied:
            return False
        if not bool(self.profile.get("encoder_disabled_on_start", False)):
            return False
        if not _ENC_WATCHDOG_AVAILABLE or self._encoder_cal is None or not self._encoder_cal.enabled:
            return False
        enc = tlm.get("enc_deg")
        if not isinstance(enc, list) or len(enc) < 4:
            return False
        joints = [
            joint_deg_from_motor_enc(
                float(enc[i]),
                self._encoder_cal.raw_zero_deg[i],
                self._encoder_cal.gearbox_ratio,
            )
            for i in range(4)
        ]
        ack = optional_request(
            self.link,
            {"cmd": "set_pos", "j": [round(v, 4) for v in joints]},
            "boot-once set_pos",
            tries=3,
            timeout=1.2,
        )
        if ack is None:
            return False
        self.targets_deg = joints
        self._boot_once_home_applied = True
        print(
            "[bridge] Boot-once home applied from enc_deg "
            f"{[round(float(v), 2) for v in enc[:4]]} -> joint "
            f"{[round(v, 3) for v in joints]}"
        )
        return True

    def _capture_axis_zero(self) -> dict[int, float]:
        samples: dict[int, list[float]] = {}
        for _ in range(20):
            pygame.event.pump()
            for axis_idx in self.centered_axes:
                samples.setdefault(axis_idx, []).append(float(self.js.get_axis(axis_idx)))
            time.sleep(0.01)
        return {idx: sum(vals) / len(vals) for idx, vals in samples.items()}

    def _axis(self, idx: int) -> float:
        if idx >= self.js.get_numaxes():
            return 0.0
        value = float(self.js.get_axis(idx))
        if idx in self.centered_axes:
            value -= self.axis_zero.get(idx, 0.0)
        dz = float(self.profile["deadzone"])
        if abs(value) < dz:
            return 0.0
        if idx in self.centered_axes:
            power = float(self.profile.get("axis_response_power", 1.0))
            if power > 1.0:
                value = (1.0 if value >= 0.0 else -1.0) * (abs(value) ** power)
        return clamp(value, -1.0, 1.0)

    def _button(self, idx: int) -> bool:
        if idx >= self.js.get_numbuttons():
            return False
        return bool(self.js.get_button(idx))

    def _edge(self, idx: int) -> bool:
        current = self._button(idx)
        prev = self.prev_buttons.get(idx, False)
        self.prev_buttons[idx] = current
        return current and not prev

    def _stop_and_disable(self) -> None:
        self.link.send({"cmd": "stop"})
        self.link.send({"cmd": "en", "on": 0})
        self.link.send({"cmd": "servo_detach", "idx": 0})
        self.motion_enabled = False
        self.motion_active = False
        self.prev_servo_active = [False, False]

    def _hold_position(self) -> None:
        self.link.send({"cmd": "hold"})
        self.motion_active = False
        self.last_hold = time.monotonic()

    def _hold_axes(self, mask: list[int]) -> None:
        self.link.send({"cmd": "hold_axes", "m": mask})
        self.last_hold = time.monotonic()

    def _print_state(self) -> None:
        now = time.monotonic()
        if now - self.last_print < 1.0 / float(self.profile["print_telemetry_hz"]):
            return
        self.last_print = now
        tlm = self.link.latest_telemetry
        if not tlm:
            return
        print(
            json.dumps(
                {
                    "enabled": self.motion_enabled,
                    "limit_override": self.limit_override_enabled,
                    "target_deg": [round(v, 1) for v in self.targets_deg],
                    "enc_deg": [round(float(v), 1) for v in tlm.get("enc_deg", [])],
                    "joint_deg": [round(float(v), 1) for v in tlm.get("joint_deg", [])],
                    "servo": [round(v, 1) for v in self.servos],
                },
                ensure_ascii=False,
            )
        )

    def run(self) -> None:
        mapping = self.profile["mapping"]
        axes = mapping["axes"]
        buttons = mapping["buttons"]
        invert = self.profile["invert_axes"]

        print(
            "Windows Xbox bridge hazir. "
            "A = enable/hold, B = stop+disable, Start = home, Ctrl+C = cikis"
        )
        print(f"Limit override startup mode: {'ACIK' if self.limit_override_enabled else 'KAPALI'}")
        print(f"Axis zero calibration: {self.axis_zero}")

        while True:
            pygame.event.pump()

            now = time.monotonic()
            dt = now - self.last_tick
            self.last_tick = now

            # OTONOM STALL CHECK — motor zorlandıysa hedefi gerçek pozisyona
            # resetler, axis için cooldown başlatır. Stick komutundan ÖNCE
            # çağrılır ki kullanıcı stall'a doğru bastığında her tick yeniden
            # geri çekilme tetiklenmesin.
            self._check_stall_and_recover()

            if self._edge(int(buttons["stop_b"])):
                self._stop_and_disable()

            if self._edge(int(buttons["home_start"])):
                self.link.send({"cmd": "home"})

            limit_override_button = int(buttons.get("limit_override_back", 6))
            if self._edge(limit_override_button):
                self._toggle_limit_override()

            enable_press = self._edge(int(buttons["deadman_a"]))
            if enable_press and not self.motion_enabled:
                self.link.send({"cmd": "en", "on": 1})
                self.motion_enabled = True

            if self.motion_enabled:
                joint_axes = [
                    self._axis(int(axes["j1"])),
                    self._axis(int(axes["j2"])),
                    self._axis(int(axes["j3"])),
                    self._axis(int(axes["j4"])),
                ]
                signs = [
                    -1.0 if invert["j1"] else 1.0,
                    -1.0 if invert["j2"] else 1.0,
                    -1.0 if invert["j3"] else 1.0,
                    -1.0 if invert["j4"] else 1.0,
                ]
                current_joint_active = [abs(v) > 0.0 for v in joint_axes]
                # MEKANİK KORUMA: candidate target hazırla, FK ile reach
                # kontrol et, sınır aşılırsa o axisin delta'sını uygulamayı
                # reddet. Diğer axisleri yine de işle.
                joint_deltas = [0.0, 0.0, 0.0, 0.0]
                for idx, axis_value in enumerate(joint_axes):
                    speed = float(self.profile["joint_max_speed_deg_s"][idx])
                    delta = axis_value * signs[idx] * speed * dt
                    joint_deltas[idx] = delta
                    candidate = self._limited_target_after_delta(idx, delta)
                    if self._candidate_safe(idx, candidate):
                        self.targets_deg[idx] = candidate
                    else:
                        # Reach limit aşılır — bu eksende delta'yı düş
                        if abs(axis_value) > 0.01:
                            self._notify_reach_block(idx, candidate)

                # WRIST LEVELING — J2/J3 hareket ederken J4'ü otomatik telafi.
                # Ağırlık merkezi J3'e yakın kalır, kol kompakt → motor torku rahat.
                # Kullanıcı J4 stick'ini bastıysa devre dışı (manuel override).
                wl = self.profile.get("wrist_leveling", {})
                if wl.get("enabled", False):
                    j4_user_threshold = float(wl.get("user_override_stick_threshold", 0.10))
                    if abs(joint_axes[3]) < j4_user_threshold:
                        c2 = float(wl.get("j2_compensation", 1.0))
                        c3 = float(wl.get("j3_compensation", 1.0))
                        delta_j4_auto = -(c2 * joint_deltas[1] + c3 * joint_deltas[2])
                        if abs(delta_j4_auto) > 1e-4:
                            candidate_j4 = self._limited_target_after_delta(3, delta_j4_auto)
                            if self._candidate_safe(3, candidate_j4):
                                self.targets_deg[3] = candidate_j4
                                current_joint_active[3] = True  # J4 aktif sayılır → komut yollanır

                wrist_step = float(self.profile["servo_step_deg_s"]["wrist"])
                gripper_step = float(self.profile["servo_step_deg_s"]["gripper"])
                servo_enabled = self.profile.get("servo_enabled", {})
                wrist_enabled = bool(servo_enabled.get("wrist", True))
                gripper_enabled = bool(servo_enabled.get("gripper", True))
                wrist_dir = (1.0 if self._button(int(buttons["wrist_rb"])) else 0.0) - (
                    1.0 if self._button(int(buttons["wrist_lb"])) else 0.0
                )
                if not wrist_enabled:
                    wrist_dir = 0.0
                lt = normalize_trigger(self._axis(int(axes["lt"])))
                rt = normalize_trigger(self._axis(int(axes["rt"])))
                trigger_deadzone = float(self.profile.get("trigger_deadzone", self.profile["deadzone"]))
                lt = 0.0 if lt < trigger_deadzone else lt
                rt = 0.0 if rt < trigger_deadzone else rt
                grip_dir = rt - lt
                if not gripper_enabled:
                    grip_dir = 0.0
                any_joint_motion = any(abs(v) > 0.0 for v in joint_axes)
                servo_active = [
                    gripper_enabled and abs(grip_dir) > 0.0,
                    wrist_enabled and abs(wrist_dir) > 0.0,
                ]
                any_servo_motion = any(servo_active)
                any_motion = any_joint_motion or any_servo_motion
                release_mask = [
                    1 if (self.prev_joint_active[i] and not current_joint_active[i]) else 0
                    for i in range(4)
                ]
                if any(release_mask):
                    self._hold_axes(release_mask)

                if any_joint_motion:
                    command_speed = float(self.profile["command_speed_deg_s"])
                    command_accel = float(self.profile["command_accel_deg_s2"])
                    if current_joint_active[2]:
                        command_speed = float(self.profile.get("j3_command_speed_deg_s", command_speed))
                        command_accel = float(self.profile.get("j3_command_accel_deg_s2", command_accel))
                    self.link.send(
                        {
                            "cmd": "move_deg",
                            "j": [round(v, 3) for v in self.targets_deg],
                            "v": command_speed,
                            "a": command_accel,
                        }
                    )
                    self.motion_active = True
                else:
                    if self.motion_active or (time.monotonic() - self.last_hold > 0.2):
                        self._hold_position()

                if servo_active[0] and servo_active[1]:
                    self.link.send({"cmd": "servo_detach", "idx": 0})
                    self.prev_servo_active = [False, False]
                else:
                    self.servos[1] += wrist_dir * wrist_step * dt
                    self.servos[0] += grip_dir * gripper_step * dt

                    wrist_lo, wrist_hi = self.profile["servo_limits_deg"]["wrist"]
                    grip_lo, grip_hi = self.profile["servo_limits_deg"]["gripper"]
                    self.servos[1] = clamp(self.servos[1], float(wrist_lo), float(wrist_hi))
                    self.servos[0] = clamp(self.servos[0], float(grip_lo), float(grip_hi))

                    if servo_active[0]:
                        self.link.send({"cmd": "servo_direct", "idx": 1, "deg": int(round(self.servos[0]))})
                    if servo_active[1]:
                        self.link.send({"cmd": "servo_direct", "idx": 2, "deg": int(round(self.servos[1]))})
                    for idx, active in enumerate(servo_active):
                        if self.prev_servo_active[idx] and not active:
                            self.link.send({"cmd": "servo_detach", "idx": idx + 1})
                    self.prev_servo_active = servo_active

                self.prev_joint_active = current_joint_active

            self._print_state()
            time.sleep(1.0 / float(self.profile["tick_hz"]))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="RobotKOL Windows Xbox -> Teensy bridge")
    parser.add_argument("--port", default=None, help="COM port override, ornek COM5")
    parser.add_argument("--profile", type=Path, default=None, help="JSON profile path")
    parser.add_argument("--joystick-index", type=int, default=0, help="Pygame joystick index")
    parser.add_argument(
        "--limit-override",
        action="store_true",
        help="Baslangicta J2/J3 aci siniri kaldirma modunu ac.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    profile = load_profile(args.profile)
    if args.limit_override:
        profile.setdefault("joint_limit_override", {})["enabled_on_start"] = True
    port = args.port or profile.get("serial_port") or autodetect_teensy_port()
    link = TeensyLink(port, int(profile["baudrate"]))

    pygame.init()
    try:
        print(json.dumps(request_with_retry(link, {"cmd": "ping"}), ensure_ascii=False))
        if bool(profile.get("encoder_disabled_on_start", False)):
            enc = optional_request(link, {"cmd": "enc_disable", "on": 1}, "encoder disable", tries=3)
            if enc is not None:
                print(json.dumps(enc, ensure_ascii=False))
        else:
            scan = optional_request(link, {"cmd": "scan_i2c"}, "I2C scan")
            if scan is not None:
                print(json.dumps(scan, ensure_ascii=False))
        startup_current = profile.get("startup_current_mA")
        if startup_current:
            current = optional_request(
                link,
                {"cmd": "set_current", "j": startup_current},
                "startup current",
                tries=3,
                timeout=1.5,
            )
            if current is not None:
                print(json.dumps(current, ensure_ascii=False))
        js = select_joystick(args.joystick_index)
        print(f"Joystick: {js.get_name()} | axes={js.get_numaxes()} buttons={js.get_numbuttons()}")
        WindowsXboxBridge(profile, js, link).run()
    except KeyboardInterrupt:
        pass
    finally:
        try:
            link.send({"cmd": "stop"})
            link.send({"cmd": "en", "on": 0})
            link.send({"cmd": "servo_detach", "idx": 0})
        except Exception:
            pass
        link.close()
        pygame.quit()


if __name__ == "__main__":
    main()
