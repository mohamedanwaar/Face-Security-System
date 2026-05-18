"""YOLOv8 pose-estimation detector — concrete :class:`DetectorPort`.

This is the surgical port of the legacy ``src/detector.py``. The pose
model, tracking, ROI polygon test, face-bbox derivation from
keypoints and overlay drawing are all preserved 1:1. The only
structural change is the return value: domain-typed
:class:`Detection` objects instead of ``dict`` blobs.
"""

from __future__ import annotations

import logging
from typing import List, Tuple

import cv2
import numpy as np

from ...application.ports import FaceRecognizerPort
from ...domain.entities import Detection, Person
from ...domain.enums import PersonStatus
from ...domain.state_machine import status_for_detection
from ...domain.value_objects import BoundingBox, Confidence, ROI

logger = logging.getLogger(__name__)


class YOLOv8Detector:
    """Person detection + ROI breach analysis via YOLOv8-pose."""

    def __init__(
        self,
        model_path: str,
        face_recognizer: FaceRecognizerPort,
        confidence_threshold: float = 0.6,
        face_check_interval: int = 5,
    ) -> None:
        logger.info("Loading YOLO model: %s", model_path)
        try:
            from ultralytics import YOLO  # imported lazily so unit tests don't pay the cost
        except ImportError as exc:  # noqa: BLE001
            raise RuntimeError(
                "ultralytics is required for YOLOv8Detector. "
                "Install with `pip install ultralytics`."
            ) from exc

        try:
            self.model = YOLO(model_path)
        except Exception as exc:
            logger.error("Failed to load model: %s", exc)
            raise

        self.classes = [0]  # COCO 0 == 'person'
        self.face_recognizer = face_recognizer
        self.confidence_threshold = float(confidence_threshold)
        self.face_check_interval = int(face_check_interval)

        # Per-track identity cache — same shape the legacy code used.
        self.identity_map: dict = {}
        self.frame_count = 0

    # ------------------------------------------------------------------
    def set_confidence_threshold(self, value: float) -> None:
        self.confidence_threshold = float(value)

    # ------------------------------------------------------------------
    def detect(
        self,
        frame: np.ndarray,
        roi: ROI,
    ) -> Tuple[np.ndarray, List[Detection]]:
        """Run the pose model and overlay annotations on ``frame``.

        Returns the (same) frame plus the list of detections.
        """
        if frame is None:
            return frame, []

        self.frame_count += 1

        results = self.model.track(
            frame,
            classes=self.classes,
            conf=self.confidence_threshold,
            persist=True,
            verbose=False,
        )

        height, width = frame.shape[:2]
        detections: List[Detection] = []

        # ROI polygon in pixel space
        roi_pixel_cnt = np.array(
            [(int(x * width), int(y * height)) for (x, y) in roi.points],
            dtype=np.int32,
        )
        cv2.polylines(
            frame, [roi_pixel_cnt], isClosed=True, color=(255, 0, 0), thickness=2
        )
        cv2.putText(
            frame,
            "Restricted Area",
            (roi_pixel_cnt[0][0], roi_pixel_cnt[0][1] - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (255, 0, 0),
            1,
        )

        for result in results:
            if result.boxes is None:
                continue

            for i, box in enumerate(result.boxes):
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                track_id = (
                    int(box.id[0].cpu().numpy()) if box.id is not None else -1
                )
                conf = float(box.conf[0].cpu().numpy())

                # Keypoints for *this* person: shape (17, 3) -> (x, y, conf)
                kpts = result.keypoints.data[i].cpu().numpy()

                # COCO keypoint indices used: 0 nose, 9 L-wrist, 10 R-wrist.
                critical_points = [
                    ("Nose", kpts[0]),
                    ("L-Wrist", kpts[9]),
                    ("R-Wrist", kpts[10]),
                ]

                is_breach = False
                breach_pts: list = []
                for _, pt_data in critical_points:
                    px, py, pt_conf = pt_data
                    if pt_conf < 0.5:
                        continue
                    px_i, py_i = int(px), int(py)
                    if cv2.pointPolygonTest(roi_pixel_cnt, (px_i, py_i), False) >= 0:
                        is_breach = True
                        breach_pts.append((px_i, py_i))

                # --- Face bbox derived from face keypoints (0..4) ------------
                face_kpts = kpts[0:5]
                valid_face_pts = face_kpts[face_kpts[:, 2] > 0.5]
                face_bbox = None
                fx1 = fy1 = fx2 = fy2 = None
                if len(valid_face_pts) >= 2:
                    bg_x1 = int(np.min(valid_face_pts[:, 0]))
                    bg_y1 = int(np.min(valid_face_pts[:, 1]))
                    bg_x2 = int(np.max(valid_face_pts[:, 0]))
                    bg_y2 = int(np.max(valid_face_pts[:, 1]))

                    cx, cy = (bg_x1 + bg_x2) // 2, (bg_y1 + bg_y2) // 2
                    w = bg_x2 - bg_x1
                    h = bg_y2 - bg_y1
                    sq_size = max(w, h)
                    padding = int(sq_size * 0.8)
                    size = sq_size + padding
                    half_size = size // 2

                    fx1 = max(0, cx - half_size)
                    fy1 = max(0, cy - half_size)
                    fx2 = min(width, cx + half_size)
                    fy2 = min(height, cy + half_size)
                    if fx2 > fx1 and fy2 > fy1:
                        face_bbox = (fx1, fy1, fx2, fy2)

                # --- Identity via face recognizer ---------------------------
                # Re-identify every `face_check_interval` frames per track,
                # and cache the result so we don't pay the cost every frame.
                name = "Unknown"
                if (
                    face_bbox is not None
                    and getattr(self.face_recognizer, "is_available", False)
                ):
                    cached = self.identity_map.get(track_id)
                    needs_check = (
                        cached is None
                        or (self.frame_count - cached.get("frame", 0))
                        >= self.face_check_interval
                    )
                    if needs_check:
                        try:
                            identified = self.face_recognizer.identify(
                                frame, face_bbox
                            )
                        except Exception:  # noqa: BLE001
                            logger.exception("Face recognizer raised")
                            identified = "Unknown"
                        # Sticky: if a previous frame matched, don't lose the
                        # identity on a single "Unknown" reading (head turned,
                        # blur, etc.). Only overwrite when we positively match.
                        if identified != "Unknown" or cached is None:
                            self.identity_map[track_id] = {
                                "name": identified,
                                "frame": self.frame_count,
                            }
                            logger.info(
                                "Face check track=%d -> '%s' (frame=%d)",
                                track_id,
                                identified,
                                self.frame_count,
                            )
                        else:
                            # Refresh the timestamp so we re-check next interval.
                            cached["frame"] = self.frame_count
                    name = self.identity_map.get(track_id, {}).get("name", "Unknown")

                is_authorized = name != "Unknown"

                status = status_for_detection(
                    is_breach=is_breach, is_authorized=is_authorized
                )
                # Colour priority: AUTHORIZED green, CRITICAL red, else green.
                if status is PersonStatus.AUTHORIZED:
                    color = (0, 255, 0)
                elif status is PersonStatus.CRITICAL:
                    color = (0, 0, 255)
                else:
                    color = (0, 255, 0)

                # --- Draw the face label/box --------------------------------
                if face_bbox is not None:
                    if is_authorized:
                        label_text = f"{name} (AUTH)"
                    elif is_breach:
                        label_text = "INTRUDER [BREACH]"
                    else:
                        label_text = name

                    cv2.putText(
                        frame,
                        label_text,
                        (fx1, fy1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        color,
                        2,
                    )
                    cv2.rectangle(frame, (fx1, fy1), (fx2, fy2), color, 2)

                detections.append(
                    Detection(
                        bbox=BoundingBox(x1, y1, x2, y2),
                        confidence=Confidence(min(max(conf, 0.0), 1.0)),
                        track_id=track_id,
                        person=Person(name=name, is_authorized=is_authorized),
                        status=status,
                        is_breach=is_breach,
                        breach_points=tuple(breach_pts),
                    )
                )

        return frame, detections
