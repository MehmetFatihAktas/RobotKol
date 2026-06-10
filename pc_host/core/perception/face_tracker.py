from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Any


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def apply_deadband(value: float, deadband: float) -> float:
    if abs(value) <= deadband:
        return 0.0
    return value


@dataclass(frozen=True)
class BoundingBox:
    x: float
    y: float
    w: float
    h: float

    @property
    def cx(self) -> float:
        return self.x + self.w / 2.0

    @property
    def cy(self) -> float:
        return self.y + self.h / 2.0

    @property
    def area(self) -> float:
        return max(0.0, self.w) * max(0.0, self.h)


@dataclass(frozen=True)
class FaceObservation:
    timestamp_ms: int
    frame_width: int
    frame_height: int
    bbox: BoundingBox
    score: float
    keypoints: dict[str, tuple[float, float]] = field(default_factory=dict)
    source: str = "unknown"

    @property
    def center_px(self) -> tuple[float, float]:
        nose = self.keypoints.get("nose_tip")
        left_eye = self.keypoints.get("left_eye")
        right_eye = self.keypoints.get("right_eye")
        if nose and left_eye and right_eye:
            eye_mid = ((left_eye[0] + right_eye[0]) / 2.0, (left_eye[1] + right_eye[1]) / 2.0)
            return (
                0.45 * self.bbox.cx + 0.35 * nose[0] + 0.20 * eye_mid[0],
                0.45 * self.bbox.cy + 0.35 * nose[1] + 0.20 * eye_mid[1],
            )
        return (self.bbox.cx, self.bbox.cy)

    @property
    def center_norm(self) -> tuple[float, float]:
        return (
            clamp(self.center_px[0] / max(1, self.frame_width), 0.0, 1.0),
            clamp(self.center_px[1] / max(1, self.frame_height), 0.0, 1.0),
        )

    @property
    def height_ratio(self) -> float:
        return clamp(self.bbox.h / max(1, self.frame_height), 0.0, 1.0)

    @property
    def roll_deg(self) -> float | None:
        """Kafa roll acisi (derece).

        Sol/sag goz pikselleri uzerinden atan2 ile hesaplanir. Cikan deger
        0 derece dik bas, pozitif kafa SOLA egik, negatif kafa SAGA egik
        anlamina gelir (BlazeFace goruntu koordinat sistemine gore).
        Eger goz keypoint'leri yoksa None doner.
        """
        le = self.keypoints.get("left_eye")
        re = self.keypoints.get("right_eye")
        if not le or not re:
            return None
        eye_l, eye_r = sorted((le, re), key=lambda p: p[0])
        dx = float(eye_r[0] - eye_l[0])
        dy = float(eye_r[1] - eye_l[1])
        if dx == 0.0 and dy == 0.0:
            return 0.0
        # MediaPipe model variants can label semantic left/right differently.
        # Sorting by image-x keeps a level face near 0 deg instead of +/-180.
        return math.degrees(math.atan2(dy, dx))


@dataclass(frozen=True)
class FaceTrackingConfig:
    target_x: float = 0.50
    target_y: float = 0.42
    target_face_height_ratio: float = 0.28
    min_score: float = 0.60
    center_ema_alpha: float = 0.35
    size_ema_alpha: float = 0.25
    roll_ema_alpha: float = 0.20
    x_deadband: float = 0.03
    y_deadband: float = 0.03
    size_deadband: float = 0.035
    roll_deadband_deg: float = 3.0
    roll_normalize_deg: float = 30.0
    lost_hold_ms: int = 1500
    lost_timeout_ms: int = 5000
    selection_distance_penalty: float = 0.35
    command_scale: float = 0.25

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "FaceTrackingConfig":
        if not data:
            return cls()
        allowed = {field.name for field in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in data.items() if k in allowed})


@dataclass(frozen=True)
class TrackingOutput:
    timestamp_ms: int
    state: str
    face_valid: bool
    score: float
    raw_center_norm: tuple[float, float] | None
    filtered_center_norm: tuple[float, float] | None
    face_height_ratio: float | None
    x_error: float
    y_error: float
    distance_error: float
    yaw_intent: float
    vertical_intent: float
    distance_intent: float
    head_roll_deg: float | None = None
    roll_intent: float = 0.0
    selected_source: str | None = None

    def as_log_record(self) -> dict[str, Any]:
        return asdict(self)


class FaceTracker:
    """Single-face tracker and visual-servo intent generator.

    The output is intentionally normalized and robot-agnostic. A positive
    yaw_intent means "turn toward image-right". A positive distance_intent means
    "screen/camera should move closer" because the face is smaller than target.
    """

    def __init__(self, config: FaceTrackingConfig | None = None):
        self.config = config or FaceTrackingConfig()
        self._center: tuple[float, float] | None = None
        self._height_ratio: float | None = None
        self._roll_deg: float | None = None
        self._last_seen_ms: int | None = None
        self._last_score: float = 0.0
        self._last_source: str | None = None

    def update(
        self,
        observations: list[FaceObservation],
        timestamp_ms: int,
    ) -> TrackingOutput:
        selected = self._select_face(observations)
        if selected is None:
            return self._lost_output(timestamp_ms)

        raw_center = selected.center_norm
        if self._center is None:
            self._center = raw_center
        else:
            a = self.config.center_ema_alpha
            self._center = (
                (1.0 - a) * self._center[0] + a * raw_center[0],
                (1.0 - a) * self._center[1] + a * raw_center[1],
            )

        raw_height = selected.height_ratio
        if self._height_ratio is None:
            self._height_ratio = raw_height
        else:
            a = self.config.size_ema_alpha
            self._height_ratio = (1.0 - a) * self._height_ratio + a * raw_height

        # Kafa roll (EMA filtreli)
        raw_roll = selected.roll_deg
        if raw_roll is not None:
            if self._roll_deg is None:
                self._roll_deg = raw_roll
            else:
                a = self.config.roll_ema_alpha
                self._roll_deg = (1.0 - a) * self._roll_deg + a * raw_roll

        self._last_seen_ms = timestamp_ms
        self._last_score = selected.score
        self._last_source = selected.source

        x_error = apply_deadband(self._center[0] - self.config.target_x, self.config.x_deadband)
        y_error = apply_deadband(self._center[1] - self.config.target_y, self.config.y_deadband)
        distance_error = apply_deadband(
            self.config.target_face_height_ratio - self._height_ratio,
            self.config.size_deadband,
        )

        # Roll intent: deadband uygula, normalize deg ile -1..+1 araligina cek
        roll_intent = 0.0
        head_roll = self._roll_deg
        if head_roll is not None:
            roll_dz = apply_deadband(head_roll, self.config.roll_deadband_deg)
            norm = max(0.001, self.config.roll_normalize_deg)
            roll_intent = clamp(roll_dz / norm, -1.0, 1.0)

        scale = max(0.001, self.config.command_scale)
        return TrackingOutput(
            timestamp_ms=timestamp_ms,
            state="TRACKING",
            face_valid=True,
            score=selected.score,
            raw_center_norm=raw_center,
            filtered_center_norm=self._center,
            face_height_ratio=self._height_ratio,
            x_error=x_error,
            y_error=y_error,
            distance_error=distance_error,
            yaw_intent=clamp(x_error / scale, -1.0, 1.0),
            vertical_intent=clamp(y_error / scale, -1.0, 1.0),
            distance_intent=clamp(distance_error / scale, -1.0, 1.0),
            head_roll_deg=head_roll,
            roll_intent=roll_intent,
            selected_source=selected.source,
        )

    def _select_face(self, observations: list[FaceObservation]) -> FaceObservation | None:
        candidates = [obs for obs in observations if obs.score >= self.config.min_score]
        if not candidates:
            return None
        if self._center is None:
            return max(candidates, key=lambda obs: (obs.score, obs.bbox.area))

        def rank(obs: FaceObservation) -> float:
            cx, cy = obs.center_norm
            dist = ((cx - self._center[0]) ** 2 + (cy - self._center[1]) ** 2) ** 0.5
            return obs.score - self.config.selection_distance_penalty * dist

        return max(candidates, key=rank)

    def _lost_output(self, timestamp_ms: int) -> TrackingOutput:
        if self._last_seen_ms is None:
            state = "NO_FACE"
        else:
            age_ms = timestamp_ms - self._last_seen_ms
            state = "LOST_HOLD" if age_ms <= self.config.lost_hold_ms else "LOST"
            if age_ms > self.config.lost_timeout_ms:
                self._center = None
                self._height_ratio = None
                self._roll_deg = None
                self._last_score = 0.0
                self._last_source = None

        return TrackingOutput(
            timestamp_ms=timestamp_ms,
            state=state,
            face_valid=False,
            score=0.0,
            raw_center_norm=None,
            filtered_center_norm=self._center,
            face_height_ratio=self._height_ratio,
            x_error=0.0,
            y_error=0.0,
            distance_error=0.0,
            yaw_intent=0.0,
            vertical_intent=0.0,
            distance_intent=0.0,
            head_roll_deg=self._roll_deg,
            roll_intent=0.0,
            selected_source=self._last_source,
        )
