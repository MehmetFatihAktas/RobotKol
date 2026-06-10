"""RobotKOL — vector-link forward kinematics for the 4-stepper + 2-servo arm.

The arm is modeled as a chain of 6 revolute joints with arbitrary 3D link
offsets at every zero-pose step. Each joint's rotation axis is defined in
its own local frame (the frame produced by all previous transformations).
At the zero pose every joint angle is 0, every local frame coincides with
its parent, and the link offsets reduce to a sequence of pure translations.

Joint chain (zero pose, all angles = 0):

    base position p1 = (80, 80, 100) mm in world  ← J1 axis origin
    J1 yaw  about +Z (local)
        link J1→J2 = (-40,   0,  60)
    J2 pitch about -X (local)
        link J2→J3 = (+40,   0, 180)
    J3 pitch about +X (local)
        link J3→J4 = (-40,   0, 180)
    J4 pitch about -X (local)
        link J4→S1 = (+30, -20, 140)
    S1 yaw  about +Z (local)
        link S1→S2 = (+15,   0,  60)
    S2 roll about +Y (local)
        link S2→tray = (-15, +80,  60)
    fixed link tray→camera = (+80,  0,   0)

With every angle = 0 the camera lens ends up at (150, 140, 780) mm in the
world frame and looks in +Z (toward the ceiling). All these numbers were
measured by hand on the physical robot — see `13_mekanik_olcu_FINAL.md`.

No external libraries beyond numpy (already a dependency through OpenCV).

This module currently provides FK only. Analytic IK for this offset-rich
6-DOF chain is non-trivial; the proportional `follow_xy_size` controller in
`face_tracking_demo.py` does not require IK. When a true `reach` mode is
needed a Jacobian-based numerical IK can be layered on top of the FK here.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Sequence

import numpy as np


# --------------------------------------------------------------------------- #
# Basic transform helpers
# --------------------------------------------------------------------------- #

def _rotation_matrix(
    axis: Sequence[float],
    angle_deg: float,
) -> np.ndarray:
    """4x4 right-hand rotation about `axis` (any nonzero length) by `angle_deg`."""
    ax, ay, az = float(axis[0]), float(axis[1]), float(axis[2])
    n = math.sqrt(ax * ax + ay * ay + az * az)
    if n == 0.0:
        return np.eye(4)
    ax, ay, az = ax / n, ay / n, az / n
    a = math.radians(angle_deg)
    c, s = math.cos(a), math.sin(a)
    t = 1.0 - c
    return np.array(
        [
            [c + ax * ax * t,      ax * ay * t - az * s, ax * az * t + ay * s, 0.0],
            [ay * ax * t + az * s, c + ay * ay * t,      ay * az * t - ax * s, 0.0],
            [az * ax * t - ay * s, az * ay * t + ax * s, c + az * az * t,      0.0],
            [0.0, 0.0, 0.0, 1.0],
        ]
    )


def _translation_matrix(vec: Sequence[float]) -> np.ndarray:
    """4x4 translation matrix."""
    T = np.eye(4)
    T[0, 3] = float(vec[0])
    T[1, 3] = float(vec[1])
    T[2, 3] = float(vec[2])
    return T


# --------------------------------------------------------------------------- #
# Geometry container
# --------------------------------------------------------------------------- #

# Joint chain at the zero pose. Each entry:
#     (axis_local_unit_vector, link_vec_to_next_joint_in_mm)
# After the loop a fixed `tray_to_camera_mm` translation places the lens.
_DEFAULT_JOINTS: tuple[tuple[tuple[float, float, float], tuple[float, float, float]], ...] = (
    (( 0.0, 0.0, 1.0), (-40.0,   0.0,  60.0)),   # J1 +Z yaw,     then J1→J2
    ((-1.0, 0.0, 0.0), ( 40.0,   0.0, 180.0)),   # J2 -X pitch,   then J2→J3
    (( 1.0, 0.0, 0.0), (-40.0,   0.0, 180.0)),   # J3 +X pitch,   then J3→J4
    ((-1.0, 0.0, 0.0), ( 30.0, -20.0, 140.0)),   # J4 -X pitch,   then J4→S1
    (( 0.0, 0.0, 1.0), ( 15.0,   0.0,  60.0)),   # S1 +Z yaw,     then S1→S2
    (( 0.0, 1.0, 0.0), (-15.0,  80.0,  60.0)),   # S2 +Y roll,    then S2→tray
)

_JOINT_NAMES: tuple[str, ...] = ("J1", "J2", "J3", "J4", "S1", "S2")


@dataclass(frozen=True)
class ArmGeometry:
    """Vector-link geometry for the RobotKOL 6-DOF arm.

    Defaults match the physically measured zero pose (camera lens ends up at
    (150, 140, 780) mm). Pass overrides to model a recalibrated robot.
    """

    base_position_mm: tuple[float, float, float] = (80.0, 80.0, 100.0)

    # See _DEFAULT_JOINTS for the layout.
    joints: tuple[tuple[tuple[float, float, float], tuple[float, float, float]], ...] = field(
        default_factory=lambda: _DEFAULT_JOINTS
    )

    tray_to_camera_mm: tuple[float, float, float] = (80.0, 0.0, 0.0)

    # Camera lens facing direction in the S2 local frame at the zero pose
    # ( +Z = pointing up to the ceiling, which is the front-camera case ).
    camera_facing_local: tuple[float, float, float] = (0.0, 0.0, 1.0)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "ArmGeometry":
        """Load from a JSON dict. Unknown keys are ignored."""
        if not data:
            return cls()
        kwargs: dict[str, Any] = {}
        if "base_position_mm" in data:
            kwargs["base_position_mm"] = tuple(float(v) for v in data["base_position_mm"])
        if "tray_to_camera_mm" in data:
            kwargs["tray_to_camera_mm"] = tuple(float(v) for v in data["tray_to_camera_mm"])
        if "camera_facing_local" in data:
            kwargs["camera_facing_local"] = tuple(float(v) for v in data["camera_facing_local"])
        if "joints" in data:
            kwargs["joints"] = tuple(
                (
                    tuple(float(v) for v in entry["axis_local"]),
                    tuple(float(v) for v in entry["link_to_next_mm"]),
                )
                for entry in data["joints"]
            )
        return cls(**kwargs)

    def joint_names(self) -> tuple[str, ...]:
        return _JOINT_NAMES


# --------------------------------------------------------------------------- #
# Forward kinematics
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class CameraPose:
    """Camera lens pose in the world frame."""
    position_mm: tuple[float, float, float]
    facing_world: tuple[float, float, float]
    # Full 4x4 transform of the camera lens frame (lens at translation,
    # camera_facing_local axis maps to facing_world).
    transform: np.ndarray = field(repr=False)


def forward_kinematics(
    angles_deg: Sequence[float],
    geom: ArmGeometry | None = None,
) -> CameraPose:
    """Camera lens pose from six joint angles (J1, J2, J3, J4, S1, S2).

    Angles are in *user* degrees with the sign / zero convention described
    in `13_mekanik_olcu_FINAL.md`:
        all-zero  →  arm vertical, camera at (150, 140, 780), facing +Z.
    """
    g = geom or ArmGeometry()
    if len(angles_deg) != len(g.joints):
        raise ValueError(
            f"forward_kinematics expects {len(g.joints)} angles, got {len(angles_deg)}"
        )

    T = _translation_matrix(g.base_position_mm)
    for (axis_local, link_vec), angle in zip(g.joints, angles_deg):
        T = T @ _rotation_matrix(axis_local, angle)
        T = T @ _translation_matrix(link_vec)
    # Fixed offset from S2-end to camera lens (no joint here).
    T = T @ _translation_matrix(g.tray_to_camera_mm)

    pos = (float(T[0, 3]), float(T[1, 3]), float(T[2, 3]))
    R = T[:3, :3]
    f = R @ np.asarray(g.camera_facing_local, dtype=float)
    facing = (float(f[0]), float(f[1]), float(f[2]))
    return CameraPose(position_mm=pos, facing_world=facing, transform=T)


def joint_positions(
    angles_deg: Sequence[float],
    geom: ArmGeometry | None = None,
) -> list[tuple[float, float, float]]:
    """Return world positions of every joint origin plus tray + camera lens.

    Order: [J1, J2, J3, J4, S1, S2, tray_center, camera_lens]
    Useful for sim / visualizer and for safety bounding-box checks.
    """
    g = geom or ArmGeometry()
    if len(angles_deg) != len(g.joints):
        raise ValueError(
            f"joint_positions expects {len(g.joints)} angles, got {len(angles_deg)}"
        )

    out: list[tuple[float, float, float]] = []
    T = _translation_matrix(g.base_position_mm)
    out.append((float(T[0, 3]), float(T[1, 3]), float(T[2, 3])))  # J1
    for (axis_local, link_vec), angle in zip(g.joints, angles_deg):
        T = T @ _rotation_matrix(axis_local, angle)
        T = T @ _translation_matrix(link_vec)
        out.append((float(T[0, 3]), float(T[1, 3]), float(T[2, 3])))  # J2..tray
    T = T @ _translation_matrix(g.tray_to_camera_mm)
    out.append((float(T[0, 3]), float(T[1, 3]), float(T[2, 3])))      # camera lens
    return out


# --------------------------------------------------------------------------- #
# Limit helpers
# --------------------------------------------------------------------------- #

def joint_limits_violation(
    joints_deg: Sequence[float],
    limits: Sequence[tuple[float, float]],
) -> list[int]:
    """Return joint indices whose value is outside the (lo, hi) bound."""
    bad: list[int] = []
    for i, val in enumerate(joints_deg):
        if i >= len(limits):
            break
        lo, hi = limits[i]
        if val < lo or val > hi:
            bad.append(i)
    return bad


def in_workspace_approx(
    target_xyz_mm: Sequence[float],
    geom: ArmGeometry | None = None,
    margin_mm: float = 10.0,
) -> bool:
    """Quick reachability check based on the sum of all link lengths.

    This is a *necessary* condition (a point further than the chain can stretch
    is unreachable) but not sufficient (some closer points may still be blocked
    by self-collision or joint limits).
    """
    g = geom or ArmGeometry()
    max_reach = sum(
        math.sqrt(sum(c * c for c in link_vec)) for _, link_vec in g.joints
    )
    max_reach += math.sqrt(sum(c * c for c in g.tray_to_camera_mm))

    base = g.base_position_mm
    dx = float(target_xyz_mm[0]) - base[0]
    dy = float(target_xyz_mm[1]) - base[1]
    dz = float(target_xyz_mm[2]) - base[2]
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    return dist + margin_mm <= max_reach


# --------------------------------------------------------------------------- #
# Workspace safety (Layer 2)
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class WorkspaceLimits:
    """Hard safety bounds checked AFTER per-joint soft limits.

    These are 'fast' checks that catch the obvious failure modes — running into
    the floor, swinging the wrist into the column base, going outside a sane
    operating volume — without doing full self-collision math.

    Defaults are deliberately conservative for the desktop / bench setup.
    """

    # Every joint origin must stay above this z (floor clearance, mm).
    floor_clearance_z_mm: float = 50.0

    # The base column (taban + J1 aktüatör) occupies a cylinder centered on
    # the J1 axis up to z = base_keepout_z_top_mm. Joints J2+ may not enter
    # this cylinder. The cylinder is only checked BELOW that z — joints above
    # the column are obviously clear regardless of XY. Set radius to 0 to
    # disable the check entirely.
    base_keepout_xy_radius_mm: float = 65.0
    base_keepout_z_top_mm: float = 105.0

    # Camera lens AABB — geniş açıldı (kullanıcı reach'i kapatıldı, sadece
    # mekanik max ulaşılabilir alan içinde tutmak için).
    camera_x_range_mm: tuple[float, float] = (-1000.0, 1000.0)
    camera_y_range_mm: tuple[float, float] = (-1000.0, 1000.0)
    camera_z_range_mm: tuple[float, float] = (50.0, 1500.0)

    # MEKANİK TORK KORUMASI — KAPALI (0 = devre dışı).
    # Bridge'in adaptif stall detection sistemi (encoder watchdog + cooldown)
    # tek koruma katmanı olarak yeterli kabul edildi. Motor zorlanırsa fault
    # tetiklenir, hedef geri çekilir, cooldown uzar = öğrenme.
    max_radial_reach_mm: float = 0.0


@dataclass(frozen=True)
class SafetyReport:
    """Result of a workspace check. `violations` is empty iff safe."""
    is_safe: bool
    violations: tuple[str, ...]
    joint_positions_mm: tuple[tuple[float, float, float], ...]


def pose_safety_report(
    angles_deg: Sequence[float],
    geom: ArmGeometry | None = None,
    limits: WorkspaceLimits | None = None,
) -> SafetyReport:
    """Run FK then verify every position satisfies the workspace limits."""
    g = geom or ArmGeometry()
    lim = limits or WorkspaceLimits()

    positions = joint_positions(angles_deg, g)
    names = list(_JOINT_NAMES) + ["tray", "camera"]

    violations: list[str] = []

    # Floor clearance
    for name, p in zip(names, positions):
        if p[2] < lim.floor_clearance_z_mm:
            violations.append(
                f"{name} below floor clearance: z={p[2]:.1f} < {lim.floor_clearance_z_mm}"
            )

    # Base column keepout — only enforced for joints whose z lies inside the
    # physical base cylinder. Joints above the column may pass through the
    # vertical axis line freely.
    if lim.base_keepout_xy_radius_mm > 0.0:
        bx, by = g.base_position_mm[0], g.base_position_mm[1]
        for name, p in zip(names[1:], positions[1:]):
            if p[2] >= lim.base_keepout_z_top_mm:
                continue
            r = math.hypot(p[0] - bx, p[1] - by)
            if r < lim.base_keepout_xy_radius_mm:
                violations.append(
                    f"{name} inside base column (xy radius {r:.1f} < "
                    f"{lim.base_keepout_xy_radius_mm}, z {p[2]:.1f} < "
                    f"{lim.base_keepout_z_top_mm})"
                )

    # Camera lens bounds
    cam = positions[-1]
    xlo, xhi = lim.camera_x_range_mm
    ylo, yhi = lim.camera_y_range_mm
    zlo, zhi = lim.camera_z_range_mm
    if not (xlo <= cam[0] <= xhi):
        violations.append(f"camera x={cam[0]:.1f} outside [{xlo}, {xhi}]")
    if not (ylo <= cam[1] <= yhi):
        violations.append(f"camera y={cam[1]:.1f} outside [{ylo}, {yhi}]")
    if not (zlo <= cam[2] <= zhi):
        violations.append(f"camera z={cam[2]:.1f} outside [{zlo}, {zhi}]")

    # MEKANİK TORK KORUMASI — kol radyal uzanma sınırı
    if lim.max_radial_reach_mm > 0.0:
        bx, by = g.base_position_mm[0], g.base_position_mm[1]
        radial = math.hypot(cam[0] - bx, cam[1] - by)
        if radial > lim.max_radial_reach_mm:
            violations.append(
                f"camera radial reach {radial:.1f} > {lim.max_radial_reach_mm} "
                f"(motor tork yetmez, kol cok uzanmis)"
            )

    return SafetyReport(
        is_safe=len(violations) == 0,
        violations=tuple(violations),
        joint_positions_mm=tuple(positions),
    )


def is_pose_safe(
    angles_deg: Sequence[float],
    geom: ArmGeometry | None = None,
    limits: WorkspaceLimits | None = None,
) -> bool:
    """Boolean shortcut over `pose_safety_report`."""
    return pose_safety_report(angles_deg, geom, limits).is_safe
