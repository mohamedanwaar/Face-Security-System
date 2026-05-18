"""Integration smoke-test for the YOLOv8 detector adapter.

Marked ``slow`` and ``integration`` — skipped automatically in CI
unless the model weights are present.
"""

from __future__ import annotations

from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = PROJECT_ROOT / "yolov8n-pose.pt"


@pytest.mark.integration
@pytest.mark.skipif(not DEFAULT_MODEL.exists(), reason="model weights not present")
def test_detector_loads_and_runs_on_blank_frame() -> None:
    np = pytest.importorskip("numpy")
    pytest.importorskip("ultralytics")

    from fess.infrastructure.detection.yolov8_detector import YOLOv8Detector
    from fess.infrastructure.face.null_recognizer import NullFaceRecognizer
    from fess.domain.value_objects import ROI

    detector = YOLOv8Detector(
        model_path=str(DEFAULT_MODEL),
        face_recognizer=NullFaceRecognizer(known_faces_dir=PROJECT_ROOT / "known_faces"),
        confidence_threshold=0.6,
    )
    blank = np.zeros((480, 640, 3), dtype=np.uint8)
    roi = ROI.from_sequence([(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)])
    annotated, detections = detector.detect(blank, roi)
    assert annotated is not None
    assert detections == []
