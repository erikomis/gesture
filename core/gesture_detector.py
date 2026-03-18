import logging
import os
import time
import urllib.request

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

logger = logging.getLogger(__name__)

MODEL_PATH = "hand_landmarker.task"
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)

# MediaPipe hand skeleton connections (21 landmarks)
_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (0, 17), (13, 17), (17, 18), (18, 19), (19, 20),
]


def _ensure_model():
    if not os.path.exists(MODEL_PATH):
        logger.info("Downloading hand landmarker model (~4 MB)...")
        try:
            urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
            logger.info("Model saved to %s", MODEL_PATH)
        except Exception as exc:
            if os.path.exists(MODEL_PATH):
                os.remove(MODEL_PATH)
            raise RuntimeError(
                f"Failed to download hand landmarker model from {MODEL_URL}: {exc}"
            ) from exc


class _LandmarkWrapper:
    """Wraps the Tasks API landmark list so GestureClassifier needs no changes."""
    def __init__(self, landmarks):
        self.landmark = landmarks


class GestureDetector:
    """Detects hand landmarks using the MediaPipe Tasks API."""

    def __init__(
        self,
        min_detection_confidence: float = 0.7,
        min_tracking_confidence: float = 0.7,
        max_num_hands: int = 1,
    ):
        _ensure_model()

        options = mp_vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=MODEL_PATH),
            running_mode=mp_vision.RunningMode.VIDEO,
            num_hands=max_num_hands,
            min_hand_detection_confidence=min_detection_confidence,
            min_hand_presence_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self._landmarker = mp_vision.HandLandmarker.create_from_options(options)
        self._start_ms = int(time.monotonic() * 1000)

    def detect(self, frame):
        """
        Process a BGR frame.
        Returns (_LandmarkWrapper, annotated_frame) or (None, annotated_frame).
        """
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        timestamp_ms = int(time.monotonic() * 1000) - self._start_ms
        result = self._landmarker.detect_for_video(mp_image, timestamp_ms)

        annotated = frame.copy()

        if result.hand_landmarks:
            lm_list = result.hand_landmarks[0]
            h, w = frame.shape[:2]

            for a, b in _CONNECTIONS:
                x1, y1 = int(lm_list[a].x * w), int(lm_list[a].y * h)
                x2, y2 = int(lm_list[b].x * w), int(lm_list[b].y * h)
                cv2.line(annotated, (x1, y1), (x2, y2), (0, 200, 0), 2)

            for lm in lm_list:
                cx, cy = int(lm.x * w), int(lm.y * h)
                cv2.circle(annotated, (cx, cy), 5, (255, 255, 255), -1)
                cv2.circle(annotated, (cx, cy), 5, (0, 150, 0), 1)

            return _LandmarkWrapper(lm_list), annotated

        return None, annotated

    def close(self):
        self._landmarker.close()
