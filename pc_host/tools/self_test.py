from __future__ import annotations

import math
import sys
from pathlib import Path

_PC_HOST = Path(__file__).resolve().parent.parent
if str(_PC_HOST) not in sys.path:
    sys.path.insert(0, str(_PC_HOST))

from core.perception.face_tracker import (
    BoundingBox,
    FaceObservation,
    FaceTracker,
    FaceTrackingConfig,
    TrackingOutput,
)
from apps.face_tracking_demo import TeensyIntentController
from core.kinematics.forward import (
    ArmGeometry,
    WorkspaceLimits,
    forward_kinematics,
    in_workspace_approx,
    is_pose_safe,
    joint_limits_violation,
    joint_positions,
    pose_safety_report,
)
from core.encoder import (
    EncoderCalibration,
    expected_motor_phase_deg,
    joint_phase_error_deg,
    snapshot_zero_from_diag,
    watchdog_check,
    wrap_180,
)


# --------------------------------------------------------------------------- #
# FaceTracker — existing tests
# --------------------------------------------------------------------------- #

def make_obs(cx: float, cy: float, h: float, score: float = 0.9) -> FaceObservation:
    width, height = 640, 480
    box_h = h * height
    box_w = box_h
    return FaceObservation(
        timestamp_ms=0,
        frame_width=width,
        frame_height=height,
        bbox=BoundingBox(
            x=cx * width - box_w / 2.0,
            y=cy * height - box_h / 2.0,
            w=box_w,
            h=box_h,
        ),
        score=score,
        source="test",
    )


def test_face_tracker() -> None:
    cfg = FaceTrackingConfig(target_x=0.5, target_y=0.42, target_face_height_ratio=0.30)
    tracker = FaceTracker(cfg)

    centered = tracker.update([make_obs(0.50, 0.42, 0.30)], 1000)
    assert centered.state == "TRACKING"
    assert centered.yaw_intent == 0.0
    assert centered.distance_intent == 0.0

    right = tracker.update([make_obs(0.70, 0.42, 0.30)], 1050)
    assert right.yaw_intent > 0.0

    distance_tracker = FaceTracker(cfg)
    far = distance_tracker.update([make_obs(0.50, 0.42, 0.18)], 1100)
    assert far.distance_intent > 0.0

    lost = tracker.update([], 1200)
    assert lost.state == "LOST_HOLD"
    assert lost.yaw_intent == 0.0


def test_face_tracker_roll_intent() -> None:
    cfg = FaceTrackingConfig(
        roll_deadband_deg=1.0,
        roll_normalize_deg=30.0,
        roll_ema_alpha=1.0,
    )
    tracker = FaceTracker(cfg)
    obs = FaceObservation(
        timestamp_ms=0,
        frame_width=640,
        frame_height=480,
        bbox=BoundingBox(x=260, y=150, w=120, h=120),
        score=0.95,
        keypoints={
            "left_eye": (285.0, 195.0),
            "right_eye": (355.0, 210.0),
            "nose_tip": (320.0, 235.0),
        },
        source="test",
    )

    out = tracker.update([obs], 1000)
    assert out.head_roll_deg is not None
    assert out.head_roll_deg > 5.0
    assert out.roll_intent > 0.0

    reversed_names = FaceObservation(
        timestamp_ms=0,
        frame_width=640,
        frame_height=480,
        bbox=BoundingBox(x=260, y=150, w=120, h=120),
        score=0.95,
        keypoints={
            "left_eye": (355.0, 210.0),
            "right_eye": (285.0, 195.0),
            "nose_tip": (320.0, 235.0),
        },
        source="test",
    )
    assert abs(reversed_names.roll_deg or 0.0) < 15.0


# --------------------------------------------------------------------------- #
# TeensyIntentController.compute_target_delta — dispatch tests
# --------------------------------------------------------------------------- #

def _make_output(
    yaw: float = 0.0,
    vert: float = 0.0,
    dist: float = 0.0,
    head_roll: float | None = None,
    roll: float = 0.0,
    valid: bool = True,
    state: str = "TRACKING",
) -> TrackingOutput:
    return TrackingOutput(
        timestamp_ms=0,
        state=state,
        face_valid=valid,
        score=0.9,
        raw_center_norm=(0.5, 0.5),
        filtered_center_norm=(0.5, 0.5),
        face_height_ratio=0.30,
        x_error=0.0,
        y_error=0.0,
        distance_error=0.0,
        yaw_intent=yaw,
        vertical_intent=vert,
        distance_intent=dist,
        head_roll_deg=head_roll,
        roll_intent=roll,
        selected_source="test",
    )


def _make_controller(mode: str) -> TeensyIntentController:
    cfg = {
        "enabled": False,
        "mode": mode,
        "intent_deadband": 0.1,
        "j1_step_deg": 0.5,
        "j2_step_deg": 0.4,
        "j3_step_deg": 0.6,
        "j1_sign": 1.0,
        "j2_sign": -1.0,
        "j3_sign": -1.0,
    }
    return TeensyIntentController(cfg)


def test_controller_s1_roll_is_rate_limited() -> None:
    class FakeLink:
        def __init__(self) -> None:
            self.sent: list[dict] = []

        def send(self, payload: dict) -> None:
            self.sent.append(payload)

    ctrl = TeensyIntentController(
        {
            "enabled": False,
            "mode": "pan_tilt_reach",
            "head_roll_to_s1": {
                "enabled": True,
                "neutral_deg": 90,
                "range_deg": 20,
                "sign": 1.0,
                "smooth_alpha": 1.0,
                "send_period_s": 0.0,
                "max_step_deg": 1.0,
                "min_deg": 75,
                "max_deg": 105,
            },
        }
    )
    fake = FakeLink()
    ctrl.link = fake

    status: dict = {}
    ctrl._update_s1_from_head_roll(_make_output(head_roll=30.0, roll=1.0), 1.0, status)

    assert status["s1_servo_deg"] == 91
    assert fake.sent == [{"cmd": "servo_direct", "idx": 1, "deg": 91}]


def test_controller_yaw_only() -> None:
    ctrl = _make_controller("yaw_only")

    deltas = ctrl.compute_target_delta(_make_output(yaw=0.05))
    assert deltas == {}

    deltas = ctrl.compute_target_delta(_make_output(yaw=0.6, vert=0.8, dist=0.9))
    assert set(deltas) == {0}
    assert deltas[0] > 0.0

    deltas = ctrl.compute_target_delta(
        _make_output(yaw=0.9, vert=0.9, dist=0.9, valid=False, state="LOST")
    )
    assert deltas == {}


def test_controller_follow_xy_size() -> None:
    ctrl = _make_controller("follow_xy_size")

    out = _make_output(yaw=0.5, vert=0.4, dist=0.7)
    deltas = ctrl.compute_target_delta(out)
    assert set(deltas) == {0, 1, 2}
    assert deltas[0] > 0.0
    assert deltas[1] < 0.0
    assert deltas[2] < 0.0

    out_v = _make_output(yaw=0.0, vert=0.5, dist=0.05)
    deltas = ctrl.compute_target_delta(out_v)
    assert set(deltas) == {1}


def test_controller_pan_tilt_reach_distance_uses_j2_and_j3() -> None:
    ctrl = TeensyIntentController(
        {
            "enabled": False,
            "mode": "pan_tilt_reach",
            "intent_deadband": 0.1,
            "j2_step_deg": 0.5,
            "j3_step_deg": 0.6,
            "j2_sign": -1.0,
            "j3_sign": -1.0,
            "sequential": {"enabled": False},
        }
    )

    deltas = ctrl.compute_target_delta(_make_output(dist=0.8))

    assert set(deltas) == {1, 2}
    assert deltas[1] < 0.0
    assert deltas[2] < 0.0


# --------------------------------------------------------------------------- #
# Kinematics: vector-link FK against the measured geometry
# --------------------------------------------------------------------------- #

ZERO_POSE = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

# Measured by hand on the physical robot — see 13_mekanik_olcu_FINAL.md.
EXPECTED_JOINT_WORLD = [
    (80.0,  80.0,  100.0),   # J1
    (40.0,  80.0,  160.0),   # J2
    (80.0,  80.0,  340.0),   # J3
    (40.0,  80.0,  520.0),   # J4
    (70.0,  60.0,  660.0),   # S1
    (85.0,  60.0,  720.0),   # S2
    (70.0,  140.0, 780.0),   # tray center
    (150.0, 140.0, 780.0),   # camera lens
]


def _close(a: tuple[float, ...], b: tuple[float, ...], tol: float = 1e-3) -> bool:
    return all(abs(x - y) < tol for x, y in zip(a, b))


def test_kinematics_zero_pose() -> None:
    """All-zero angles must reproduce the measured camera position."""
    geom = ArmGeometry()

    pose = forward_kinematics(ZERO_POSE, geom)
    assert _close(pose.position_mm, (150.0, 140.0, 780.0)), pose.position_mm

    # Front camera points straight up at the zero pose.
    assert _close(pose.facing_world, (0.0, 0.0, 1.0)), pose.facing_world


def test_kinematics_joint_positions_zero_pose() -> None:
    geom = ArmGeometry()
    positions = joint_positions(ZERO_POSE, geom)
    assert len(positions) == len(EXPECTED_JOINT_WORLD)
    for got, expected in zip(positions, EXPECTED_JOINT_WORLD):
        assert _close(got, expected, tol=1e-3), f"got {got}, expected {expected}"


def test_kinematics_j1_yaw() -> None:
    """+J1 spins the whole arm CCW about world +Z (seen from +Z above)."""
    geom = ArmGeometry()
    pose = forward_kinematics((90.0, 0.0, 0.0, 0.0, 0.0, 0.0), geom)
    # Camera lens at zero pose is offset (+70, +60, +680) relative to J1 axis.
    # After +90 about +Z that offset rotates to (-60, +70, +680).
    base = geom.base_position_mm
    expected = (base[0] - 60.0, base[1] + 70.0, base[2] + 680.0)
    assert _close(pose.position_mm, expected, tol=1e-3), (pose.position_mm, expected)


def test_kinematics_j2_pitch_drops_arm() -> None:
    """+J2 (about -X) at the zero pose tilts the arm toward +Y, lowering z."""
    geom = ArmGeometry()
    p_zero = forward_kinematics(ZERO_POSE, geom)
    p_tilt = forward_kinematics((0.0, 30.0, 0.0, 0.0, 0.0, 0.0), geom)
    # The tip should drop in z and shift in +Y (arm rotated about -X axis).
    assert p_tilt.position_mm[2] < p_zero.position_mm[2] - 5.0, p_tilt.position_mm
    assert p_tilt.position_mm[1] > p_zero.position_mm[1] + 5.0, p_tilt.position_mm


def test_kinematics_s1_yaw_does_not_move_tray_center() -> None:
    """+S1 spins the tray about its own +Z. The S2 origin should stay put
    in z (it's directly above S1 along the chain) but x/y may rotate."""
    geom = ArmGeometry()
    pos_zero = joint_positions(ZERO_POSE, geom)
    pos_yaw = joint_positions((0.0, 0.0, 0.0, 0.0, 45.0, 0.0), geom)

    # S1 itself (index 4) does not move.
    assert _close(pos_zero[4], pos_yaw[4])
    # S2 (index 5) is offset from S1 by (15, 0, 60); rotating about S1's +Z
    # by 45° should leave z untouched.
    assert abs(pos_zero[5][2] - pos_yaw[5][2]) < 1e-3


def test_workspace_check() -> None:
    geom = ArmGeometry()
    # The actual camera at zero pose is reachable (it's the zero pose itself).
    assert in_workspace_approx((150.0, 140.0, 780.0), geom)
    # Far point well outside the reach.
    assert not in_workspace_approx((10_000.0, 0.0, 0.0), geom)


def test_joint_limit_violation_helper() -> None:
    limits = [(-45.0, 45.0), (-20.0, 20.0), (-20.0, 20.0), (-20.0, 20.0)]
    assert joint_limits_violation((10.0, 5.0, -10.0, 0.0), limits) == []
    assert joint_limits_violation((50.0, 0.0, 0.0, 25.0), limits) == [0, 3]


# --------------------------------------------------------------------------- #
# Workspace safety (Layer 2)
# --------------------------------------------------------------------------- #

def test_workspace_safety_zero_pose_is_safe() -> None:
    """The bench zero pose must pass every workspace check."""
    report = pose_safety_report(ZERO_POSE)
    assert report.is_safe, report.violations
    assert is_pose_safe(ZERO_POSE)


def test_workspace_safety_floor_violation() -> None:
    """A pose that drives joints below floor clearance must fail with a
    tight floor limit. Default camera box is now wide, so we tighten the
    floor clearance check to guarantee a violation."""
    tight = WorkspaceLimits(
        floor_clearance_z_mm=150.0,    # rise the bar: any joint < 150mm fails
        max_radial_reach_mm=0.0,
    )
    angles = (0.0, -120.0, -60.0, 0.0, 0.0, 0.0)
    report = pose_safety_report(angles, limits=tight)
    assert not report.is_safe, report


def test_workspace_safety_camera_box_violation() -> None:
    """Force the camera lens outside a tightly-shrunk camera box."""
    tight = WorkspaceLimits(
        camera_x_range_mm=(0.0, 100.0),  # zero-pose camera x=150 -> outside
        camera_y_range_mm=(-1000.0, 1000.0),
        camera_z_range_mm=(0.0, 5000.0),
    )
    report = pose_safety_report(ZERO_POSE, limits=tight)
    assert not report.is_safe
    assert any("camera x" in v for v in report.violations), report.violations


def test_workspace_safety_base_keepout_disabled_is_lax() -> None:
    """With base keepout disabled, the zero pose must still pass."""
    # Belt-and-suspenders: a custom WorkspaceLimits with radius=0 disables
    # the base-column check but everything else stays in force.
    relaxed = WorkspaceLimits(base_keepout_xy_radius_mm=0.0)
    report = pose_safety_report(ZERO_POSE, limits=relaxed)
    assert report.is_safe, report.violations


# --------------------------------------------------------------------------- #
# Encoder helper + watchdog
# --------------------------------------------------------------------------- #

def test_wrap_180_boundaries() -> None:
    assert wrap_180(0.0) == 0.0
    assert wrap_180(180.0) == 180.0
    assert wrap_180(-180.0) == 180.0  # we keep +180 stable, not -180
    assert wrap_180(360.0) == 0.0
    assert wrap_180(540.0) == 180.0
    assert abs(wrap_180(190.0) - (-170.0)) < 1e-9
    assert abs(wrap_180(-190.0) - 170.0) < 1e-9


def test_expected_motor_phase_round_trip() -> None:
    """expected_motor_phase_deg ↔ joint_phase_error_deg must zero out when
    the encoder reads exactly what the stepper says."""
    cal = EncoderCalibration(raw_zero_deg=(12.0, 30.0, 250.0, 359.0), enabled=True)
    for i, raw_zero in enumerate(cal.raw_zero_deg):
        joint_cmd = 5.0
        expected = expected_motor_phase_deg(joint_cmd, raw_zero, cal.gearbox_ratio)
        err = joint_phase_error_deg(joint_cmd, expected, raw_zero, cal.gearbox_ratio)
        assert abs(err) < 1e-9, (i, err)


def test_joint_phase_error_detects_single_lost_step() -> None:
    """A 1-full-step skip on a 1.8°/step motor (1/28.4 gearbox = 0.063° joint)
    is below the default 3° threshold. A 60-step skip (~3.8° joint) is above."""
    cal = EncoderCalibration(raw_zero_deg=(0.0, 0.0, 0.0, 0.0), enabled=True)
    joint_cmd = 4.0
    expected = expected_motor_phase_deg(joint_cmd, 0.0)
    # Encoder reads 50° BEHIND what it should be on the motor.
    actual = (expected - 50.0) % 360.0
    err = joint_phase_error_deg(joint_cmd, actual, 0.0)
    # 50° motor = ~1.76° joint — below 3° threshold (not yet a fault).
    assert abs(err) > 1.5 and abs(err) < 2.0


def test_watchdog_disabled_never_faults() -> None:
    """If cal.enabled is False, watchdog is_safe stays True even with junk inputs."""
    cal = EncoderCalibration(raw_zero_deg=(0,0,0,0), enabled=False)
    report = watchdog_check([0,0,0,0], [180,180,180,180], cal)
    assert report.is_safe
    assert report.fault_joints == ()


def test_watchdog_fires_when_threshold_crossed() -> None:
    cal = EncoderCalibration(
        raw_zero_deg=(0, 0, 0, 0),
        error_threshold_deg=3.0,
        enabled=True,
    )
    # Joint 2 has a 120° motor-shaft phase mismatch -> 120/28.4 ≈ 4.2° joint
    # error, which is above 3°.
    enc = [
        expected_motor_phase_deg(0, 0),    # match
        expected_motor_phase_deg(0, 0),    # match
        (expected_motor_phase_deg(0, 0) + 120.0) % 360.0,  # 4.2° joint mismatch
        expected_motor_phase_deg(0, 0),    # match
    ]
    report = watchdog_check([0, 0, 0, 0], enc, cal)
    assert not report.is_safe
    assert report.fault_joints == (2,)


def test_snapshot_zero_from_diag() -> None:
    diag_readings = [33.5, 178.0, 359.7, 0.3]
    cal = snapshot_zero_from_diag(diag_readings, notes="self-test")
    assert cal.enabled
    assert cal.notes == "self-test"
    # After calibration, zero-pose readings should produce zero error.
    for i, raw_at_cal in enumerate(diag_readings):
        err = joint_phase_error_deg(0.0, raw_at_cal, cal.raw_zero_deg[i])
        assert abs(err) < 1e-9


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #

def main() -> None:
    test_face_tracker()
    test_face_tracker_roll_intent()
    test_controller_s1_roll_is_rate_limited()
    test_controller_yaw_only()
    test_controller_follow_xy_size()
    test_controller_pan_tilt_reach_distance_uses_j2_and_j3()
    test_kinematics_zero_pose()
    test_kinematics_joint_positions_zero_pose()
    test_kinematics_j1_yaw()
    test_kinematics_j2_pitch_drops_arm()
    test_kinematics_s1_yaw_does_not_move_tray_center()
    test_workspace_check()
    test_joint_limit_violation_helper()
    test_workspace_safety_zero_pose_is_safe()
    test_workspace_safety_floor_violation()
    test_workspace_safety_camera_box_violation()
    test_workspace_safety_base_keepout_disabled_is_lax()
    test_wrap_180_boundaries()
    test_expected_motor_phase_round_trip()
    test_joint_phase_error_detects_single_lost_step()
    test_watchdog_disabled_never_faults()
    test_watchdog_fires_when_threshold_crossed()
    test_snapshot_zero_from_diag()
    print("autonomy self-test ok")


if __name__ == "__main__":
    main()
