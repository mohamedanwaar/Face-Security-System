"""dlib-backed face recognizer (concrete :class:`FaceRecognizerPort`).

The legacy ``FaceAuthenticator`` blended library loading, file I/O and
identification into one class. We keep all three behaviours but split
them: file I/O lives in :class:`KnownFacesRepo`, this class focuses
on the matching algorithm.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Tuple

import cv2
import numpy as np

from .known_faces_repo import KnownFacesRepo

logger = logging.getLogger(__name__)


class DlibFaceRecognizer:
    """Recognizes faces against a folder of labeled images."""

    def __init__(self, known_faces_dir: Path, tolerance: float = 0.5) -> None:
        self._tolerance = float(tolerance)
        self.known_faces_dir = Path(known_faces_dir)
        self._encodings: List[np.ndarray] = []
        self._names: List[str] = []
        self._fr = None
        self._available = False

        self._load_library()
        self._repo = KnownFacesRepo(known_faces_dir, self._fr)
        if self._available:
            self._encodings, self._names = self._repo.load_all()
        else:
            logger.warning("Face Recognition is DISABLED (library not available).")

    # ------------------------------------------------------------------
    @property
    def is_available(self) -> bool:
        return self._available

    # ------------------------------------------------------------------
    def _load_library(self) -> None:
        try:
            import face_recognition  # type: ignore

            self._fr = face_recognition
            self._available = True
            logger.info("face_recognition library loaded successfully.")
        except Exception as exc:  # noqa: BLE001
            self._fr = None
            self._available = False
            logger.error("Failed to load face_recognition: %s", exc)

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        self._encodings.clear()
        self._names.clear()
        if self._available:
            self._encodings, self._names = self._repo.load_all()

    # ------------------------------------------------------------------
    def identify(
        self, frame: np.ndarray, bbox: Tuple[int, int, int, int]
    ) -> str:
        if not self._available or not self._encodings:
            return "Unknown"
        x1, y1, x2, y2 = bbox
        try:
            face_img = frame[y1:y2, x1:x2]
            if face_img.size == 0:
                return "Unknown"

            rgb_face = cv2.cvtColor(face_img, cv2.COLOR_BGR2RGB)
            rgb_face = np.array(rgb_face, dtype=np.uint8)

            encodings = self._fr.face_encodings(rgb_face)
            if not encodings:
                return "Unknown"

            matches = self._fr.compare_faces(
                self._encodings, encodings[0], tolerance=self._tolerance
            )
            if True in matches:
                return self._names[matches.index(True)]
            return "Unknown"

        except Exception:  # noqa: BLE001
            logger.exception("Face identification error")
            return "Unknown"

    # ------------------------------------------------------------------
    def save_known_face(self, frame: np.ndarray, name: str) -> str:
        """Write the captured frame as ``<name>.jpg`` and refresh."""
        filepath = self.known_faces_dir / f"{name}.jpg"
        ok = cv2.imwrite(str(filepath), frame)
        if not ok:
            raise IOError(f"Failed to write {filepath}")
        self.refresh()
        return str(filepath)
