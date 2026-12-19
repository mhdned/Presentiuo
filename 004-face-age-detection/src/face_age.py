"""Detect faces in an image and estimate a fixed age range for each face."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"

FACE_PROTOTXT = MODELS_DIR / "deploy.prototxt"
FACE_MODEL = MODELS_DIR / "res10_300x300_ssd_iter_140000.caffemodel"
AGE_PROTOTXT = MODELS_DIR / "age_deploy.prototxt"
AGE_MODEL = MODELS_DIR / "age_net.caffemodel"

REQUIRED_MODELS = (FACE_PROTOTXT, FACE_MODEL, AGE_PROTOTXT, AGE_MODEL)

AGE_RANGES = (
    "(0-2)",
    "(4-6)",
    "(8-12)",
    "(15-20)",
    "(25-32)",
    "(38-43)",
    "(48-53)",
    "(60-100)",
)

FACE_MEAN_VALUES = (104.0, 117.0, 123.0)
AGE_MEAN_VALUES = (78.4263377603, 87.7689143744, 114.895847746)


@dataclass(frozen=True)
class FaceResult:
    """One detected face with its predicted age range."""

    box: tuple[int, int, int, int]  # x1, y1, x2, y2 in image pixels
    age_range: str
    confidence: float


def missing_models() -> list[str]:
    """Return names of model files that have not been downloaded yet."""
    return [path.name for path in REQUIRED_MODELS if not path.is_file()]


@lru_cache(maxsize=1)
def _load_nets() -> tuple[cv2.dnn_Net, cv2.dnn_Net]:
    missing = missing_models()
    if missing:
        raise FileNotFoundError(
            "مدل‌های لازم دانلود نشده‌اند: "
            + ", ".join(missing)
            + " — ابتدا `python scripts/download_models.py` را اجرا کنید."
        )
    face_net = cv2.dnn.readNetFromCaffe(str(FACE_PROTOTXT), str(FACE_MODEL))
    age_net = cv2.dnn.readNetFromCaffe(str(AGE_PROTOTXT), str(AGE_MODEL))
    return face_net, age_net


def analyze_image(image: np.ndarray, face_threshold: float = 0.5) -> list[FaceResult]:
    """Find faces in a BGR image and predict an age range for each one."""
    if image is None or image.size == 0:
        raise ValueError("تصویر ورودی خالی یا نامعتبر است.")

    face_net, age_net = _load_nets()
    height, width = image.shape[:2]

    blob = cv2.dnn.blobFromImage(
        cv2.resize(image, (300, 300)),
        1.0,
        (300, 300),
        FACE_MEAN_VALUES,
    )
    face_net.setInput(blob)
    detections = face_net.forward()

    results: list[FaceResult] = []

    for i in range(detections.shape[2]):
        detection_confidence = float(detections[0, 0, i, 2])
        if detection_confidence < face_threshold:
            continue

        x1 = max(0, int(detections[0, 0, i, 3] * width))
        y1 = max(0, int(detections[0, 0, i, 4] * height))
        x2 = min(width - 1, int(detections[0, 0, i, 5] * width))
        y2 = min(height - 1, int(detections[0, 0, i, 6] * height))
        if x2 <= x1 or y2 <= y1:
            continue

        # A small margin helps the age model see the whole face.
        margin_x = int((x2 - x1) * 0.15)
        margin_y = int((y2 - y1) * 0.15)
        fx1 = max(0, x1 - margin_x)
        fy1 = max(0, y1 - margin_y)
        fx2 = min(width, x2 + margin_x)
        fy2 = min(height, y2 + margin_y)

        face = image[fy1:fy2, fx1:fx2]
        if face.size == 0:
            continue

        age_blob = cv2.dnn.blobFromImage(
            face,
            1.0,
            (227, 227),
            AGE_MEAN_VALUES,
            swapRB=False,
        )
        age_net.setInput(age_blob)
        predictions = age_net.forward()[0]
        best_index = int(np.argmax(predictions))

        results.append(
            FaceResult(
                box=(x1, y1, x2, y2),
                age_range=AGE_RANGES[best_index],
                confidence=float(predictions[best_index]),
            )
        )

    # Left-to-right order makes results easier to match with people in the photo.
    results.sort(key=lambda item: item.box[0])
    return results


def annotate_image(image: np.ndarray, faces: list[FaceResult]) -> np.ndarray:
    """Draw a box and an age-range label around every detected face."""
    output = image.copy()
    height, width = output.shape[:2]
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = max(0.55, width / 1100)
    thickness = max(1, int(round(scale * 2)))
    color = (62, 166, 74)  # BGR green

    for face in faces:
        x1, y1, x2, y2 = face.box
        cv2.rectangle(output, (x1, y1), (x2, y2), color, thickness)

        label = f"{face.age_range}  {face.confidence * 100:.0f}%"
        (text_width, text_height), _ = cv2.getTextSize(label, font, scale, thickness)
        label_top = max(0, y1 - text_height - 12)
        label_bottom = label_top + text_height + 10
        cv2.rectangle(
            output,
            (x1, label_top),
            (min(width - 1, x1 + text_width + 10), label_bottom),
            color,
            -1,
        )
        cv2.putText(
            output,
            label,
            (x1 + 5, label_bottom - 6),
            font,
            scale,
            (255, 255, 255),
            thickness,
            cv2.LINE_AA,
        )

    return output
