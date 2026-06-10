from __future__ import annotations

import urllib.request
from pathlib import Path
from typing import Any

from .face_tracker import BoundingBox, FaceObservation


class MediaPipeFaceDetector:
    """MediaPipe Tasks short-range face detector wrapper.

    This backend uses the BlazeFace short-range model, which is appropriate for
    close desktop/tablet distance. Current MediaPipe releases use the Tasks API,
    so the model is stored as a local TFLite asset.
    """

    MODEL_URL = (
        "https://storage.googleapis.com/mediapipe-models/face_detector/"
        "blaze_face_short_range/float16/1/blaze_face_short_range.tflite"
    )
    DEFAULT_MODEL_PATH = (
        Path(__file__).resolve().parents[2]
        / "autonomy"
        / "models"
        / "blaze_face_short_range.tflite"
    )

    _KEYPOINT_NAMES = (
        "right_eye",
        "left_eye",
        "nose_tip",
        "mouth_center",
        "right_ear_tragion",
        "left_ear_tragion",
    )

    def __init__(
        self,
        min_detection_confidence: float = 0.60,
        model_selection: int = 0,
        model_path: str | None = None,
    ):
        del model_selection  # kept for config compatibility with the old API.
        try:
            import mediapipe as mp
            from mediapipe.tasks import python
            from mediapipe.tasks.python import vision
        except ImportError as exc:
            raise RuntimeError(
                "mediapipe is not installed. Install pc_host/requirements.txt first."
            ) from exc

        self._mp = mp
        self._vision = vision
        self._model_path = Path(model_path) if model_path else self.DEFAULT_MODEL_PATH
        self._ensure_model(self._model_path)
        options = vision.FaceDetectorOptions(
            base_options=python.BaseOptions(model_asset_path=str(self._model_path)),
            running_mode=vision.RunningMode.VIDEO,
            min_detection_confidence=min_detection_confidence,
        )
        self._detector = vision.FaceDetector.create_from_options(options)
        self._last_timestamp_ms = -1

    def _ensure_model(self, path: Path) -> None:
        if path.exists():
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(self.MODEL_URL, path)

    def close(self) -> None:
        self._detector.close()

    def detect(self, frame_bgr: Any, timestamp_ms: int) -> list[FaceObservation]:
        try:
            import cv2
        except ImportError as exc:
            raise RuntimeError("opencv-python is not installed.") from exc

        if timestamp_ms <= self._last_timestamp_ms:
            timestamp_ms = self._last_timestamp_ms + 1
        self._last_timestamp_ms = timestamp_ms

        height, width = frame_bgr.shape[:2]
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=frame_rgb)
        result = self._detector.detect_for_video(mp_image, timestamp_ms)
        observations: list[FaceObservation] = []

        for det in result.detections or []:
            box = det.bounding_box
            x = max(0.0, float(box.origin_x))
            y = max(0.0, float(box.origin_y))
            w = max(0.0, float(box.width))
            h = max(0.0, float(box.height))
            score = float(det.categories[0].score) if det.categories else 0.0

            keypoints: dict[str, tuple[float, float]] = {}
            for name, kp in zip(self._KEYPOINT_NAMES, det.keypoints or []):
                keypoints[name] = (float(kp.x * width), float(kp.y * height))

            observations.append(
                FaceObservation(
                    timestamp_ms=timestamp_ms,
                    frame_width=width,
                    frame_height=height,
                    bbox=BoundingBox(x=x, y=y, w=w, h=h),
                    score=score,
                    keypoints=keypoints,
                    source="mediapipe_tasks_blazeface_short_range",
                )
            )

        return observations
