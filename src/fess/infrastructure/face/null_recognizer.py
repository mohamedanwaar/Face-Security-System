"""Fallback recognizer used when dlib / face_recognition isn't installed.

Always reports the face as Unknown but never raises, so the rest of
the system continues to function (intruders are still detected,
authorized labels just don't appear). Still persists captured faces
to disk so the user can install dlib later and have them ready.
"""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import cv2
import numpy as np


class NullFaceRecognizer:
    """Object Detection Only mode — no identity recognition."""

    def __init__(self, known_faces_dir: Path = Path("known_faces")) -> None:
        self.known_faces_dir = Path(known_faces_dir)
        self.known_faces_dir.mkdir(parents=True, exist_ok=True)

    @property
    def is_available(self) -> bool:
        return False

    def identify(
        self, frame: np.ndarray, bbox: Tuple[int, int, int, int]
    ) -> str:
        return "Unknown"

    def refresh(self) -> None:
        return None

    def save_known_face(self, frame: np.ndarray, name: str) -> str:
        filepath = self.known_faces_dir / f"{name}.jpg"
        ok = cv2.imwrite(str(filepath), frame)
        if not ok:
            raise IOError(f"Failed to write {filepath}")
        return str(filepath)
