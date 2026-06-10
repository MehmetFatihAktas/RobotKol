from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
import time
from pathlib import Path
from typing import Any

# pc_host paketini sys.path'e ekle ki "core" mutlak importu calissin
_PC_HOST = Path(__file__).resolve().parent.parent  # pc_host/
if str(_PC_HOST) not in sys.path:
    sys.path.insert(0, str(_PC_HOST))

from core.perception.face_tracker import (  # noqa: E402
    FaceTracker, FaceTrackingConfig, TrackingOutput,
)
from core.perception.mediapipe_detector import MediaPipeFaceDetector  # noqa: E402
from core.kinematics.forward import pose_safety_report  # noqa: E402
from core.comm.teensy_link import TeensyLink  # noqa: E402
from core.encoder import (  # noqa: E402
    EncoderCalibration,
    watchdog_check,
    joint_deg_from_motor_enc,
    DEFAULT_CALIBRATION_PATH,
)


DEFAULT_CONFIG: dict[str, Any] = {
    "camera": {
        "source": 0,
        "index": 0,
        "url": "",
        "backend": "auto",
        "width": 640,
        "height": 480,
        "buffer_size": 1,
        "reconnect_after_failed_reads": 120,
    },
    "detector": {
        "min_detection_confidence": 0.60,
        "model_selection": 0,
    },
    "tracking": {
        "target_x": 0.50,
        "target_y": 0.42,
        "target_face_height_ratio": 0.28,
        "min_score": 0.60,
        "center_ema_alpha": 0.35,
        "size_ema_alpha": 0.25,
        "x_deadband": 0.03,
        "y_deadband": 0.03,
        "size_deadband": 0.035,
        "lost_hold_ms": 1500,
        "lost_timeout_ms": 5000,
        "selection_distance_penalty": 0.35,
        "command_scale": 0.25,
    },
    "logging": {
        "jsonl_path": "",
        "print_hz": 5.0,
    },
    "teensy": {
        "enabled": False,
        "port": "",
        "baudrate": 115200,
        "autodetect": True,
        "mode": "yaw_only",
        "send_hz": 5.0,
        "intent_deadband": 0.12,
        "j1_step_deg": 0.35,
        "j2_step_deg": 0.30,
        "j3_step_deg": 0.15,
        "j1_sign": 1.0,
        "j2_sign": -1.0,
        "j3_sign": -1.0,
        "joint_limits_deg": [[-45, 45], [-60, 45], [-45, 15], [-20, 20]],
        "initial_targets_deg": [0, 0, 0, 0],
        "speed_deg_s": 3.0,
        "accel_deg_s2": 6.0,
        "shutdown": "stop_disable",
    },
}


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = json.loads(json.dumps(base))
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(path: Path | None) -> dict[str, Any]:
    if path is None:
        return json.loads(json.dumps(DEFAULT_CONFIG))
    with path.open("r", encoding="utf-8") as fh:
        return deep_merge(DEFAULT_CONFIG, json.load(fh))


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def source_from_config(camera_cfg: dict[str, Any]) -> int | str:
    source = camera_cfg.get("url") or camera_cfg.get("source")
    if source in (None, ""):
        source = camera_cfg.get("index", 0)
    if isinstance(source, str):
        try:
            return int(source)
        except ValueError:
            return source
    return int(source)


def open_capture(camera_cfg: dict[str, Any]) -> tuple[Any, int | str]:
    import cv2

    source = source_from_config(camera_cfg)
    backend = str(camera_cfg.get("backend", "auto")).lower()
    backend_map = {
        "dshow": cv2.CAP_DSHOW,
        "ffmpeg": cv2.CAP_FFMPEG,
        "msmf": cv2.CAP_MSMF,
        "any": cv2.CAP_ANY,
    }

    if backend == "auto":
        if isinstance(source, int) and os.name == "nt":
            cap = cv2.VideoCapture(source, cv2.CAP_DSHOW)
        elif isinstance(source, str):
            cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
        else:
            cap = cv2.VideoCapture(source)
    else:
        if backend not in backend_map:
            raise RuntimeError(f"Unknown OpenCV backend: {backend}")
        cap = cv2.VideoCapture(source, backend_map[backend])

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, int(camera_cfg["width"]))
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, int(camera_cfg["height"]))
    cap.set(cv2.CAP_PROP_BUFFERSIZE, int(camera_cfg.get("buffer_size", 1)))
    return cap, source


def autodetect_teensy_port() -> str:
    try:
        from serial.tools import list_ports
    except ImportError as exc:
        raise RuntimeError("pyserial is not installed; install requirements first.") from exc

    for port in list_ports.comports():
        if port.vid == 0x16C0 and port.pid == 0x0483:
            return port.device
    for port in list_ports.comports():
        desc = port.description or ""
        if "Teensy" in desc or "USB Serial Device" in desc:
            return port.device
    raise RuntimeError("Teensy COM port could not be auto-detected.")


def import_teensy_link():
    return TeensyLink


class TeensyIntentController:
    SUPPORTED_MODES = ("yaw_only", "follow_xy_size", "pan_tilt_reach")

    def __init__(self, cfg: dict[str, Any]):
        self.cfg = cfg
        self.enabled = bool(cfg.get("enabled", False))
        self.mode = str(cfg.get("mode", "yaw_only"))
        if self.mode not in self.SUPPORTED_MODES:
            raise RuntimeError(
                f"Teensy mode '{self.mode}' is not supported. "
                f"Allowed: {self.SUPPORTED_MODES}"
            )
        self.send_period_s = 1.0 / max(0.1, float(cfg.get("send_hz", 5.0)))
        self.intent_deadband = float(cfg.get("intent_deadband", 0.12))
        self.j1_step_deg = float(cfg.get("j1_step_deg", 0.35))
        self.j2_step_deg = float(cfg.get("j2_step_deg", 0.30))
        self.j3_step_deg = float(cfg.get("j3_step_deg", 0.40))
        self.j4_step_deg = float(cfg.get("j4_step_deg", 0.30))
        # SIMPLE MOD destegi: distance_tracking_enabled=false -> J2/J3 reach
        # tamamen atlanir. Default true ki eski configler etkilenmesin.
        self.distance_tracking_enabled = bool(cfg.get("distance_tracking_enabled", True))
        self.j1_sign = float(cfg.get("j1_sign", 1.0))
        self.j2_sign = float(cfg.get("j2_sign", -1.0))
        self.j3_sign = float(cfg.get("j3_sign", -1.0))
        self.j4_sign = float(cfg.get("j4_sign", 1.0))
        self.speed_deg_s = float(cfg.get("speed_deg_s", 5.0))
        self.accel_deg_s2 = float(cfg.get("accel_deg_s2", 15.0))
        self.startup_current_mA = cfg.get("startup_current_mA")
        self.skip_workspace_safety = bool(
            cfg.get("skip_workspace_safety", False)
            or cfg.get("skip_workspace_safety_in_yaw_only", False)
        )
        self.skip_encoder_watchdog = bool(cfg.get("skip_encoder_watchdog", False))
        wl = cfg.get("wrist_leveling", {}) or {}
        self.wrist_leveling_enabled = bool(wl.get("enabled", False))
        self.wrist_j2_compensation = float(wl.get("j2_compensation", 0.5))
        self.wrist_j3_compensation = float(wl.get("j3_compensation", 1.0))
        # Sequential pan_tilt_reach esikleri (configurable)
        seq = cfg.get("sequential", {}) or {}
        self.sequential_enabled = bool(seq.get("enabled", True))
        self.j2_lean_threshold = float(seq.get("j2_lean_threshold", -5.0))
        self.j3_return_threshold = float(seq.get("j3_return_threshold", -3.0))
        self.j2_faz2_slow = float(seq.get("j2_faz2_slow", 0.5))
        # Kafa roll -> S1 servo (tepsi paralel donus)
        hr = cfg.get("head_roll_to_s1", {}) or {}
        self.s1_enabled = bool(hr.get("enabled", False))
        self.s1_idx = int(hr.get("idx", 1))
        self.s1_neutral_deg = float(hr.get("neutral_deg", 90.0))
        self.s1_range_deg = float(hr.get("range_deg", 12.0))
        self.s1_sign = float(hr.get("sign", 1.0))
        self.s1_smooth_alpha = float(hr.get("smooth_alpha", 0.20))
        self.s1_send_period_s = float(hr.get("send_period_s", 0.20))
        self.s1_resend_period_s = float(hr.get("resend_period_s", 1.2))
        self.s1_max_step_deg = max(0.1, float(hr.get("max_step_deg", 1.0)))
        self.s1_min_deg = float(hr.get("min_deg", 75.0))
        self.s1_max_deg = float(hr.get("max_deg", 105.0))
        self._s1_target_smoothed = self.s1_neutral_deg
        self._s1_last_sent_deg = -1
        self._s1_last_sent_t = 0.0
        # Encoder watchdog — loads the persisted calibration once. If the file
        # is missing or .enabled is False, watchdog is a no-op.
        self.encoder_cal = EncoderCalibration.load(DEFAULT_CALIBRATION_PATH)
        self.encoder_fault_latched = False
        self._boot_once_home_applied = False
        self.targets = [float(v) for v in cfg.get("initial_targets_deg", [0, 0, 0, 0])][:4]
        while len(self.targets) < 4:
            self.targets.append(0.0)
        self.limits = [(float(lo), float(hi)) for lo, hi in cfg.get("joint_limits_deg", [])][:4]
        while len(self.limits) < 4:
            self.limits.append((-180.0, 180.0))
        self.link = None
        self.last_send = 0.0
        self.port = ""

        if not self.enabled:
            return

        TeensyLink = import_teensy_link()
        self.port = str(cfg.get("port") or "")
        if not self.port and bool(cfg.get("autodetect", True)):
            self.port = autodetect_teensy_port()
        if not self.port:
            raise RuntimeError("Teensy port is required when Teensy control is enabled.")

        self.link = TeensyLink(self.port, int(cfg.get("baudrate", 115200)))
        print(json.dumps(self._request_with_retry({"cmd": "ping"}), ensure_ascii=False))
        if self.startup_current_mA:
            print(
                json.dumps(
                    self._request_with_retry({"cmd": "set_current", "j": self.startup_current_mA}),
                    ensure_ascii=False,
                )
            )
        self._sync_targets_from_telemetry()
        self.link.send({"cmd": "en", "on": 1})
        if self.s1_enabled and self.mode == "pan_tilt_reach":
            neutral = int(round(clamp(self.s1_neutral_deg, self.s1_min_deg, self.s1_max_deg)))
            self.link.send({"cmd": "servo_direct", "idx": self.s1_idx, "deg": neutral})
            self._s1_last_sent_deg = neutral
            self._s1_last_sent_t = time.monotonic()
        print(f"[teensy] enabled on {self.port}; mode={self.mode}; targets={self.targets}")

        # WARMUP: yuz takibi baslamadan onceki guvenli pozisyona gec
        self._auto_warmup_to_pose()

    def _move_to_pose_blocking(
        self,
        pose: list[float],
        speed_deg_s: float,
        accel_deg_s2: float,
        wait_timeout_s: float,
        tolerance_deg: float,
        label: str,
    ) -> bool:
        """Robotu yavasca verilen poza gonder ve hedefe ulasana kadar bekle.

        True doner ulasti, False doner timeout.
        """
        if self.link is None:
            return False
        # Soft limit clamp her eklem icin
        target = [
            float(clamp(p, lo, hi))
            for p, (lo, hi) in zip(pose, self.limits)
        ]
        while len(target) < 4:
            target.append(0.0)

        print(
            f"[{label}] hedefe gidiliyor: {[round(v, 2) for v in target]} "
            f"@ {speed_deg_s} deg/s"
        )
        self.link.send({
            "cmd": "move_deg",
            "j": target,
            "v": float(speed_deg_s),
            "a": float(accel_deg_s2),
        })
        self.targets = list(target)

        deadline = time.monotonic() + wait_timeout_s
        last_print = 0.0
        while time.monotonic() < deadline:
            tlm = self.link.latest_telemetry
            if tlm and isinstance(tlm.get("joint_deg"), list) and len(tlm["joint_deg"]) >= 4:
                joints = [float(v) for v in tlm["joint_deg"][:4]]
                err = max(abs(j - t) for j, t in zip(joints, target))
                now = time.monotonic()
                if now - last_print > 1.0:
                    print(
                        f"[{label}] joint_deg={[round(v, 1) for v in joints]}, "
                        f"max_err={err:.2f}"
                    )
                    last_print = now
                if err <= tolerance_deg:
                    print(f"[{label}] hedefe ulasti.")
                    return True
            time.sleep(0.1)
        print(f"[{label}] {wait_timeout_s:.1f} sn timeout, devam ediliyor.")
        return False

    def _auto_warmup_to_pose(self) -> None:
        warmup = self.cfg.get("auto_warmup", {}) or {}
        if not bool(warmup.get("enabled", False)):
            print("[warmup] devre disi, yuz takibi dogrudan baslar.")
            return
        pose = list(warmup.get("pose_deg", [0, -35, -20, -50]))[:4]
        while len(pose) < 4:
            pose.append(0.0)
        self._move_to_pose_blocking(
            pose=pose,
            speed_deg_s=float(warmup.get("speed_deg_s", 2.0)),
            accel_deg_s2=float(warmup.get("accel_deg_s2", 4.0)),
            wait_timeout_s=float(warmup.get("wait_timeout_s", 20.0)),
            tolerance_deg=float(warmup.get("tolerance_deg", 1.5)),
            label="warmup",
        )
        print("[warmup] tamamlandi, yuz takibi basliyor.")

    def _request_with_retry(
        self,
        payload: dict[str, Any],
        *,
        tries: int = 5,
        timeout: float = 1.5,
        delay_s: float = 0.5,
    ) -> dict[str, Any]:
        if self.link is None:
            raise RuntimeError("Teensy link is not open.")
        last_error: Exception | None = None
        for _ in range(tries):
            try:
                return self.link.request(payload, timeout=timeout)
            except Exception as exc:
                last_error = exc
                time.sleep(delay_s)
        raise TimeoutError(f"Teensy command failed after retries: {payload!r}") from last_error

    def compute_target_delta(self, output: TrackingOutput) -> dict[int, float]:
        """Pure function: which joint target should change and by how much.

        Returns a mapping of joint index (0=J1, 1=J2, 2=J3) to delta in degrees.
        State-free — does not touch self.targets, self.link, or self.last_send,
        so it is safe to call in tests with `enabled=False`.
        """
        deltas: dict[int, float] = {}
        if not (output.face_valid and output.state == "TRACKING"):
            return deltas

        if abs(output.yaw_intent) > self.intent_deadband:
            deltas[0] = output.yaw_intent * self.j1_step_deg * self.j1_sign

        if self.mode == "follow_xy_size":
            if abs(output.vertical_intent) > self.intent_deadband:
                deltas[1] = output.vertical_intent * self.j2_step_deg * self.j2_sign
            if abs(output.distance_intent) > self.intent_deadband:
                deltas[2] = output.distance_intent * self.j3_step_deg * self.j3_sign

        elif self.mode == "pan_tilt_reach":
            # J1 = yaw (yuze yatay takip)
            # J4 = pitch (yuze dikey takip)
            if abs(output.vertical_intent) > self.intent_deadband:
                deltas[3] = output.vertical_intent * self.j4_step_deg * self.j4_sign

            # SIMPLE MOD: distance_tracking_enabled=false -> J2/J3 reach tamamen
            # atlanir. Tork yetersizligi olan setuplarda kullanilir.
            if self.distance_tracking_enabled and abs(output.distance_intent) > self.intent_deadband:
                di = output.distance_intent
                if self.sequential_enabled:
                    j2_now = self.targets[1]
                    j3_now = self.targets[2]
                    if di > 0:  # YAKLAS istek (kullanici uzaklasti)
                        if j2_now > self.j2_lean_threshold:
                            # FAZ 1: sadece J2 yatar, J3 bekler
                            deltas[1] = di * self.j2_step_deg * self.j2_sign
                        else:
                            # FAZ 2: J2 yavaslar, J3 reach baslar
                            deltas[1] = di * self.j2_step_deg * self.j2_sign * self.j2_faz2_slow
                            deltas[2] = di * self.j3_step_deg * self.j3_sign
                    else:  # UZAKLAS istek -- GERI DONUS
                        if j3_now < self.j3_return_threshold:
                            deltas[2] = di * self.j3_step_deg * self.j3_sign
                        else:
                            deltas[1] = di * self.j2_step_deg * self.j2_sign
                else:
                    # LINEAR: J2 ve J3 ayni anda hareket eder
                    deltas[1] = di * self.j2_step_deg * self.j2_sign
                    deltas[2] = di * self.j3_step_deg * self.j3_sign

            # WRIST LEVELING: J3 bukulurken J4 telafi (tepsi yatay).
            if self.wrist_leveling_enabled and (1 in deltas or 2 in deltas):
                levelling = -(
                    self.wrist_j2_compensation * deltas.get(1, 0.0)
                    + self.wrist_j3_compensation * deltas.get(2, 0.0)
                )
                deltas[3] = deltas.get(3, 0.0) + levelling

        return deltas

    def _sync_targets_from_telemetry(self, timeout_s: float = 1.5) -> None:
        if self.link is None:
            return
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            tlm = self.link.latest_telemetry
            if tlm and isinstance(tlm.get("joint_deg"), list) and len(tlm["joint_deg"]) >= 4:
                # Once boot-once homing'i dene (encoder snapshot -> set_pos).
                if self._apply_boot_once_home(tlm):
                    return
                self.targets = [float(v) for v in tlm["joint_deg"][:4]]
                print(f"[teensy] synced targets from joint_deg: {[round(v, 2) for v in self.targets]}")
                return
            time.sleep(0.05)
        print("[teensy] warning: telemetry joint_deg not seen; using configured initial_targets_deg")

    def _apply_boot_once_home(self, tlm: dict[str, Any]) -> bool:
        """Encoder boot snapshot -> joint_deg hesapla -> set_pos gonder.

        Encoder calibration enabled olmaliki raw_zero biliniyor olsun. Telemetri'deki
        enc_deg firmware boot anindaki tek-okuma snapshot'i (encoder_disabled=true
        default oldugu icin loop'ta okumamis, taze degil ama referans poz icin OK).
        """
        if self._boot_once_home_applied:
            return False
        if self.encoder_cal is None or not self.encoder_cal.enabled:
            return False
        enc = tlm.get("enc_deg")
        if not isinstance(enc, list) or len(enc) < 4:
            return False
        joints = [
            joint_deg_from_motor_enc(
                float(enc[i]),
                self.encoder_cal.raw_zero_deg[i],
                self.encoder_cal.gearbox_ratio,
            )
            for i in range(4)
        ]
        try:
            self._request_with_retry({"cmd": "set_pos", "j": [round(v, 4) for v in joints]},
                                     tries=3, timeout=1.2, delay_s=0.3)
        except Exception as exc:
            print(f"[teensy] set_pos retry failed: {exc}; fallback to joint_deg sync")
            return False
        self.targets = joints
        self._boot_once_home_applied = True
        print(
            f"[teensy] BOOT-ONCE HOME applied from enc_deg "
            f"{[round(float(v), 2) for v in enc[:4]]} -> joint "
            f"{[round(v, 3) for v in joints]}"
        )
        return True

    def _limited_target_after_delta(self, idx: int, delta: float) -> float:
        current = self.targets[idx]
        lo, hi = self.limits[idx]
        lo = float(lo)
        hi = float(hi)
        if current < lo:
            return current + delta if delta > 0.0 else current
        if current > hi:
            return current + delta if delta < 0.0 else current
        return clamp(current + delta, lo, hi)

    def _update_s1_from_head_roll(
        self,
        output: TrackingOutput,
        now: float,
        status: dict[str, Any],
    ) -> None:
        status["head_roll_deg"] = (
            round(output.head_roll_deg, 2) if output.head_roll_deg is not None else None
        )
        status["roll_intent"] = round(output.roll_intent, 3)
        status["s1_enabled"] = self.s1_enabled
        status["s1_servo_idx"] = self.s1_idx
        status["s1_servo_deg"] = int(round(self._s1_target_smoothed))
        status["s1_servo_sent"] = False

        if not self.s1_enabled or self.mode != "pan_tilt_reach" or self.link is None:
            return
        if not output.face_valid or output.head_roll_deg is None:
            return

        raw_target = self.s1_neutral_deg + output.roll_intent * self.s1_range_deg * self.s1_sign
        raw_target = clamp(raw_target, self.s1_min_deg, self.s1_max_deg)

        alpha = clamp(self.s1_smooth_alpha, 0.01, 1.0)
        filtered = (1.0 - alpha) * self._s1_target_smoothed + alpha * raw_target
        step = clamp(
            filtered - self._s1_target_smoothed,
            -self.s1_max_step_deg,
            self.s1_max_step_deg,
        )
        self._s1_target_smoothed = clamp(
            self._s1_target_smoothed + step,
            self.s1_min_deg,
            self.s1_max_deg,
        )
        status["s1_servo_deg"] = int(round(self._s1_target_smoothed))

        if (now - self._s1_last_sent_t) < self.s1_send_period_s:
            return

        deg = int(round(self._s1_target_smoothed))
        resend_due = (now - self._s1_last_sent_t) >= self.s1_resend_period_s
        if deg == self._s1_last_sent_deg and not resend_due:
            return

        try:
            self.link.send({"cmd": "servo_direct", "idx": self.s1_idx, "deg": deg})
        except Exception as exc:
            status["s1_servo_error"] = str(exc)
            return

        self._s1_last_sent_deg = deg
        self._s1_last_sent_t = now
        status["s1_servo_sent"] = True

    def update(self, output: TrackingOutput) -> dict[str, Any]:
        status: dict[str, Any] = {
            "enabled": self.enabled,
            "mode": self.mode,
            "targets_deg": [round(v, 3) for v in self.targets],
            "sent": False,
        }
        if not self.enabled or self.link is None:
            return status

        now = time.monotonic()

        # ENCODER WATCHDOG (Layer 3) — runs every tick before we compute any
        # new commands. Once the watchdog latches a fault it does not clear
        # itself until the demo restarts; the robot is left disabled.
        #
        # NOTE: boot-once modunda firmware loop'ta encoder okumuyor, enc_deg
        # cache'lenmis sabit deger. Robot hareket edince joint_deg degisir ama
        # enc_deg sabit kalir -> sahte fault. skip_encoder_watchdog=true ile
        # devre disi birakilir.
        tlm = self.link.latest_telemetry if self.link else None
        if tlm and self.encoder_cal.enabled and not self.skip_encoder_watchdog:
            wd = watchdog_check(
                tlm.get("joint_deg", [0.0] * 4),
                tlm.get("enc_deg", [0.0] * 4),
                self.encoder_cal,
            )
            if not wd.is_safe:
                if not self.encoder_fault_latched:
                    self.encoder_fault_latched = True
                    # Emergency stop on first detection.
                    self.link.send({"cmd": "stop"})
                    self.link.send({"cmd": "en", "on": 0})
                status["encoder_fault"] = True
                status["encoder_fault_joints"] = list(wd.fault_joints)
                status["encoder_q_err_deg"] = [round(v, 3) for v in wd.q_err_deg]
                return status
        if self.encoder_fault_latched:
            status["encoder_fault"] = True  # stay latched
            return status

        self._update_s1_from_head_roll(output, now, status)

        if now - self.last_send < self.send_period_s:
            return status
        self.last_send = now

        deltas = self.compute_target_delta(output)

        # Step 1: build the CANDIDATE targets (clamped by per-joint soft limits)
        candidate = list(self.targets)
        for idx, delta in deltas.items():
            candidate[idx] = self._limited_target_after_delta(idx, delta)

        # Step 2: workspace safety check on the candidate via FK.
        # Servos S1, S2 are not driven by this controller yet — assume 0.
        # YAW_ONLY / PAN_TILT_REACH / skip_workspace_safety flag -> bypass.
        skip_ws = (
            self.mode == "yaw_only"
            or self.skip_workspace_safety
        )
        if not skip_ws:
            fk_angles = tuple(candidate) + (0.0, 0.0)
            report = pose_safety_report(fk_angles)
            if not report.is_safe:
                status["safety_blocked"] = True
                status["safety_violations"] = list(report.violations)
                # Refuse to apply this round's deltas — keep the existing targets.
                return status

        # Step 3: apply (state-only; the move_deg send happens later).
        for idx, delta in deltas.items():
            self.targets[idx] = candidate[idx]
            status[f"delta_j{idx + 1}_deg"] = round(delta, 4)

        payload = {
            "cmd": "move_deg",
            "j": [round(v, 3) for v in self.targets],
            "v": self.speed_deg_s,
            "a": self.accel_deg_s2,
        }
        self.link.send(payload)
        status["targets_deg"] = [round(v, 3) for v in self.targets]
        status["sent"] = True
        status["payload"] = payload

        return status

    def close(self) -> None:
        if self.link is None:
            return
        try:
            # AUTO PARK: kapatmadan once robotu guvenli pozisyona geri don
            park_cfg = self.cfg.get("auto_park_on_close", {}) or {}
            if bool(park_cfg.get("enabled", False)):
                pose = list(park_cfg.get("pose_deg", [0, 0, 0, 0]))[:4]
                while len(pose) < 4:
                    pose.append(0.0)
                # S1 servoyu da neutral'a al (90)
                if self.s1_enabled:
                    try:
                        self.link.send({
                            "cmd": "servo_direct",
                            "idx": self.s1_idx,
                            "deg": int(round(self.s1_neutral_deg)),
                        })
                    except Exception:
                        pass
                try:
                    self._move_to_pose_blocking(
                        pose=pose,
                        speed_deg_s=float(park_cfg.get("speed_deg_s", 3.0)),
                        accel_deg_s2=float(park_cfg.get("accel_deg_s2", 6.0)),
                        wait_timeout_s=float(park_cfg.get("wait_timeout_s", 12.0)),
                        tolerance_deg=float(park_cfg.get("tolerance_deg", 2.0)),
                        label="park",
                    )
                except Exception as exc:
                    print(f"[park] uyari: {exc}")

            shutdown = str(self.cfg.get("shutdown", "hold"))
            if shutdown == "stop_disable":
                self.link.send({"cmd": "stop"})
                self.link.send({"cmd": "en", "on": 0})
            else:
                self.link.send({"cmd": "soft_stop"})
                self.link.send({"cmd": "hold"})
        finally:
            self.link.close()


def draw_overlay(frame: Any, output: TrackingOutput, config: FaceTrackingConfig) -> None:
    import cv2

    h, w = frame.shape[:2]
    target = (int(config.target_x * w), int(config.target_y * h))
    cv2.drawMarker(frame, target, (0, 255, 255), markerType=cv2.MARKER_CROSS, markerSize=22, thickness=2)

    if output.filtered_center_norm:
        cx = int(output.filtered_center_norm[0] * w)
        cy = int(output.filtered_center_norm[1] * h)
        color = (0, 220, 0) if output.face_valid else (0, 165, 255)
        cv2.circle(frame, (cx, cy), 8, color, 2)
        cv2.line(frame, target, (cx, cy), color, 1)

    labels = intent_labels(output)
    text_lines = [
        f"state={output.state} score={output.score:.2f}",
        f"cmd J1={labels['j1']} VERT={labels['vertical']} DIST={labels['distance']}",
        f"err x={output.x_error:+.3f} y={output.y_error:+.3f} dist={output.distance_error:+.3f}",
        f"intent yaw={output.yaw_intent:+.2f} vertical={output.vertical_intent:+.2f} dist={output.distance_intent:+.2f}",
        "q/esc: quit",
    ]
    for idx, text in enumerate(text_lines):
        y = 24 + idx * 24
        cv2.putText(frame, text, (12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(frame, text, (12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (255, 255, 255), 1, cv2.LINE_AA)


def intent_labels(output: TrackingOutput, threshold: float = 0.05) -> dict[str, str]:
    def label(value: float, neg: str, pos: str) -> str:
        if value > threshold:
            return pos
        if value < -threshold:
            return neg
        return "HOLD"

    return {
        "j1": label(output.yaw_intent, "LEFT", "RIGHT"),
        "vertical": label(output.vertical_intent, "UP", "DOWN"),
        "distance": label(output.distance_intent, "FARTHER", "CLOSER"),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="RobotKOL face tracking demo with optional Teensy output")
    parser.add_argument("--config", type=Path, default=None, help="JSON config path")
    parser.add_argument("--camera-index", type=int, default=None, help="OpenCV camera index override")
    parser.add_argument("--camera-source", default=None, help="OpenCV source override: index, URL, or file path")
    parser.add_argument("--camera-url", default=None, help="IP camera stream URL override")
    parser.add_argument(
        "--opencv-backend",
        choices=("auto", "dshow", "ffmpeg", "msmf", "any"),
        default=None,
        help="OpenCV backend override",
    )
    parser.add_argument("--log-jsonl", type=Path, default=None, help="JSONL log path override")
    parser.add_argument("--no-display", action="store_true", help="Run without cv2.imshow")
    parser.add_argument("--enable-teensy", action="store_true", help="Send safe yaw-only move_deg commands to Teensy")
    parser.add_argument("--teensy-port", default=None, help="Teensy COM port override")
    parser.add_argument(
        "--teensy-mode",
        choices=("yaw_only", "follow_xy_size", "pan_tilt_reach"),
        default=None,
        help="Teensy control mode",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = load_config(args.config)
    if args.camera_index is not None:
        cfg["camera"]["index"] = args.camera_index
        cfg["camera"]["source"] = args.camera_index
        cfg["camera"]["url"] = ""
    if args.camera_source is not None:
        cfg["camera"]["source"] = args.camera_source
        cfg["camera"]["url"] = ""
    if args.camera_url is not None:
        cfg["camera"]["url"] = args.camera_url
    if args.opencv_backend is not None:
        cfg["camera"]["backend"] = args.opencv_backend
    if args.log_jsonl is not None:
        cfg["logging"]["jsonl_path"] = str(args.log_jsonl)
    if args.enable_teensy:
        cfg["teensy"]["enabled"] = True
    if args.teensy_port is not None:
        cfg["teensy"]["port"] = args.teensy_port
    if args.teensy_mode is not None:
        cfg["teensy"]["mode"] = args.teensy_mode

    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("opencv-python is not installed.") from exc

    cap = None
    detector = None
    teensy = None
    cap, video_source = open_capture(cfg["camera"])
    if not cap.isOpened():
        raise RuntimeError(f"Camera could not be opened: source={video_source!r}")
    print(f"[camera] source={video_source!r} backend={cfg['camera'].get('backend', 'auto')}")

    detector = MediaPipeFaceDetector(**cfg["detector"])
    tracking_config = FaceTrackingConfig.from_dict(cfg.get("tracking"))
    tracker = FaceTracker(tracking_config)
    teensy = TeensyIntentController(cfg.get("teensy", {}))

    log_path = Path(cfg["logging"].get("jsonl_path") or "") if cfg["logging"].get("jsonl_path") else None
    log_fh = None
    if log_path:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_fh = log_path.open("a", encoding="utf-8")

    print_period = 1.0 / max(0.1, float(cfg["logging"].get("print_hz", 5.0)))
    last_print = 0.0

    try:
        failed_reads = 0
        reconnect_after = int(cfg["camera"].get("reconnect_after_failed_reads", 120))
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                failed_reads += 1
                if failed_reads == 1 or failed_reads % 30 == 0:
                    print(f"WARNING: camera frame read failed ({failed_reads}); retrying...")
                if reconnect_after > 0 and failed_reads >= reconnect_after:
                    print("[camera] reconnecting video source...")
                    cap.release()
                    time.sleep(0.5)
                    cap, video_source = open_capture(cfg["camera"])
                    if not cap.isOpened():
                        raise RuntimeError(f"Camera reconnect failed: source={video_source!r}")
                    failed_reads = 0
                time.sleep(0.05)
                continue
            failed_reads = 0

            timestamp_ms = int(time.monotonic() * 1000)
            observations = detector.detect(frame, timestamp_ms)
            output = tracker.update(observations, timestamp_ms)
            record = output.as_log_record()
            record["command_labels"] = intent_labels(output)
            record["video_source"] = str(video_source)
            record["teensy"] = teensy.update(output)

            if log_fh:
                log_fh.write(json.dumps(record, separators=(",", ":")) + "\n")
                log_fh.flush()

            now = time.monotonic()
            if now - last_print >= print_period:
                last_print = now
                print(json.dumps(record, ensure_ascii=False))

            if not args.no_display:
                draw_overlay(frame, output, tracking_config)
                cv2.imshow("RobotKOL face tracking - log only", frame)
                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q")):
                    break
    except Exception:
        traceback.print_exc()
        print("Face tracking demo stopped because of the error above.")
        print("Press Enter to close this console.")
        try:
            input()
        except EOFError:
            pass
    finally:
        if log_fh:
            log_fh.close()
        if teensy:
            teensy.close()
        if detector:
            detector.close()
        if cap:
            cap.release()
        if not args.no_display:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
