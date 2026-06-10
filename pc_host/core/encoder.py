"""RobotKOL — AS5600 encoder helper for the 4-stepper arm.

The Teensy firmware reads each AS5600 raw value and ships the corresponding
motor-shaft angle (0..360°, gearbox-PRE) as the `enc_deg` telemetry field.
The user-side joint angle (gearbox-POST) is shipped separately as
`joint_deg`, derived from the AccelStepper counter.

This module performs the steps that the firmware deliberately leaves to the PC host:

1. **Boot-time calibration.** When the arm is sitting at the mechanical zero
   pose, the user (or `manual_cli` `cal_zero` command) snapshots the four
   AS5600 motor-shaft angles. Those four numbers go into
   `pc_host/autonomy/config/encoder_calibration.json`. From then on we know what
   "joint = 0" means in raw motor-shaft terms.

2. **Phase-based watchdog.** Every telemetry tick we compute the motor-shaft
   angle the firmware *should* be seeing if the stepper counter were honest:

       expected_motor = (joint_step_deg * G + raw_zero) mod 360

   We wrap the difference between this and the actual AS5600 reading into
   (-180, +180], divide by the gearbox ratio to get a JOINT-degree error,
   and trigger a fault when it exceeds `error_threshold_deg`. This catches
   step skipping, mechanical jams, and cable pulls without needing to know
   how many full motor revolutions have happened.

The module is fully PC-host-side; it does not depend on the firmware doing
anything beyond what `03_pc_host_teensy_protokol.md` already documents.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


GEARBOX_RATIO_DEFAULT = 28.4    # planetary gearbox per 03_pc_host_teensy_protokol.md
N_STEPPER_JOINTS = 4
DEFAULT_CALIBRATION_PATH = Path("pc_host/autonomy/config/encoder_calibration.json")


# --------------------------------------------------------------------------- #
# Calibration dataclass
# --------------------------------------------------------------------------- #

@dataclass
class EncoderCalibration:
    """Persistent encoder zero offsets plus watchdog parameters."""

    # Motor-shaft angle (0..360°) read from each AS5600 when the arm was at
    # the user-zero pose. After calibration this is what "joint=0" means.
    raw_zero_deg: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)

    # Planetary gearbox ratio. AS5600 sits PRE-gearbox so we divide by this
    # to translate motor-shaft phase error into joint-degree error.
    gearbox_ratio: float = GEARBOX_RATIO_DEFAULT

    # Joint-degree gap that fires the watchdog. 3° is loose enough to ignore
    # PWM jitter / mid-step interpolation but tight enough to catch a single
    # missed full step (1 full step = 1.8°/28.4 ≈ 0.063° joint).
    error_threshold_deg: float = 3.0

    # When False, watchdog never faults — useful for first bench-up when
    # cal_zero has not been run yet.
    enabled: bool = False

    # Free-text notes from cal_zero (timestamp, who calibrated, etc.).
    notes: str = ""

    @classmethod
    def load(cls, path: Path | str | None = None) -> "EncoderCalibration":
        p = Path(path) if path is not None else DEFAULT_CALIBRATION_PATH
        if not p.exists():
            return cls()
        data = json.loads(p.read_text(encoding="utf-8"))
        raw = data.get("raw_zero_deg", [0.0, 0.0, 0.0, 0.0])
        if len(raw) != N_STEPPER_JOINTS:
            raw = (list(raw) + [0.0] * N_STEPPER_JOINTS)[:N_STEPPER_JOINTS]
        return cls(
            raw_zero_deg=tuple(float(v) for v in raw),
            gearbox_ratio=float(data.get("gearbox_ratio", GEARBOX_RATIO_DEFAULT)),
            error_threshold_deg=float(data.get("error_threshold_deg", 3.0)),
            enabled=bool(data.get("enabled", False)),
            notes=str(data.get("notes", "")),
        )

    def save(self, path: Path | str | None = None) -> Path:
        p = Path(path) if path is not None else DEFAULT_CALIBRATION_PATH
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            json.dumps(
                {
                    "raw_zero_deg": list(self.raw_zero_deg),
                    "gearbox_ratio": self.gearbox_ratio,
                    "error_threshold_deg": self.error_threshold_deg,
                    "enabled": self.enabled,
                    "notes": self.notes,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        return p


# --------------------------------------------------------------------------- #
# Math helpers
# --------------------------------------------------------------------------- #

def wrap_180(angle_deg: float) -> float:
    """Wrap an angle into (-180, +180]."""
    a = ((float(angle_deg) + 180.0) % 360.0) - 180.0
    # Make sure +180 stays as +180, not -180 (boundary stability).
    if a == -180.0:
        a = 180.0
    return a


def expected_motor_phase_deg(
    joint_step_deg: float,
    raw_zero_deg: float,
    gearbox_ratio: float = GEARBOX_RATIO_DEFAULT,
) -> float:
    """The 0..360° AS5600 reading we'd expect if the stepper counter is true."""
    return (joint_step_deg * gearbox_ratio + raw_zero_deg) % 360.0


def joint_deg_from_motor_enc(
    enc_deg_motor: float,
    raw_zero_deg: float,
    gearbox_ratio: float = GEARBOX_RATIO_DEFAULT,
) -> float:
    """AS5600 motor-shaft reading -> joint angle (relative to raw_zero).

    Note: AS5600 is single-revolution (0..360°). For multi-turn joint motion
    this returns only the residual within one motor revolution / gearbox_ratio.
    With gearbox=28.4, the natural range is ±~6.3° per motor turn.
    """
    delta_motor = wrap_180(float(enc_deg_motor) - float(raw_zero_deg))
    return delta_motor / float(gearbox_ratio)


def joint_phase_error_deg(
    joint_step_deg: float,
    enc_motor_deg: float,
    raw_zero_deg: float,
    gearbox_ratio: float = GEARBOX_RATIO_DEFAULT,
) -> float:
    """Joint-degree error between commanded position and actual encoder read.

    Computes the difference in MOTOR-shaft phase first (so multi-turn motor
    rotations cancel out cleanly), then divides by the gearbox ratio.
    Positive result means the encoder is AHEAD of the stepper counter.
    """
    expected_motor = expected_motor_phase_deg(joint_step_deg, raw_zero_deg, gearbox_ratio)
    phase_err_motor = wrap_180(float(enc_motor_deg) - expected_motor)
    return phase_err_motor / gearbox_ratio


# --------------------------------------------------------------------------- #
# Watchdog
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class WatchdogReport:
    """Snapshot of the encoder-vs-stepper consistency check."""
    q_step_deg: tuple[float, ...]
    enc_motor_deg: tuple[float, ...]
    q_err_deg: tuple[float, ...]
    fault_joints: tuple[int, ...]
    is_safe: bool
    enabled: bool


def watchdog_check(
    joint_step_deg: Sequence[float],
    enc_motor_deg: Sequence[float],
    cal: EncoderCalibration,
) -> WatchdogReport:
    """Compare commanded joint positions against AS5600 phase readings.

    If `cal.enabled` is False the watchdog returns is_safe=True regardless —
    use this until you've snapshotted raw zeros with `cal_zero`.
    """
    n = min(len(joint_step_deg), len(enc_motor_deg), N_STEPPER_JOINTS)
    q_step: list[float] = []
    enc_m: list[float] = []
    q_err: list[float] = []
    faults: list[int] = []

    for i in range(n):
        step_deg = float(joint_step_deg[i])
        enc_deg = float(enc_motor_deg[i])
        err = joint_phase_error_deg(
            step_deg,
            enc_deg,
            cal.raw_zero_deg[i],
            cal.gearbox_ratio,
        )
        q_step.append(step_deg)
        enc_m.append(enc_deg)
        q_err.append(err)
        if cal.enabled and abs(err) > cal.error_threshold_deg:
            faults.append(i)

    return WatchdogReport(
        q_step_deg=tuple(q_step),
        enc_motor_deg=tuple(enc_m),
        q_err_deg=tuple(q_err),
        fault_joints=tuple(faults),
        is_safe=len(faults) == 0,
        enabled=cal.enabled,
    )


# --------------------------------------------------------------------------- #
# Convenience: snapshot the current pose as the new zero
# --------------------------------------------------------------------------- #

def snapshot_zero_from_diag(
    diag_enc_deg: Sequence[float],
    cal: EncoderCalibration | None = None,
    notes: str = "",
    enable: bool = True,
) -> EncoderCalibration:
    """Take the AS5600 reading the firmware just returned and store it.

    Pass the `enc_deg` list straight out of a `diag` JSON response. The other
    calibration parameters (gearbox ratio, threshold) carry over from the
    optional `cal` argument or fall back to defaults.
    """
    base = cal or EncoderCalibration()
    if len(diag_enc_deg) < N_STEPPER_JOINTS:
        raise ValueError(
            f"diag returned only {len(diag_enc_deg)} encoder readings; "
            f"need {N_STEPPER_JOINTS}"
        )
    raw_zero = tuple(float(v) % 360.0 for v in list(diag_enc_deg)[:N_STEPPER_JOINTS])
    return EncoderCalibration(
        raw_zero_deg=raw_zero,
        gearbox_ratio=base.gearbox_ratio,
        error_threshold_deg=base.error_threshold_deg,
        enabled=enable,
        notes=notes,
    )
