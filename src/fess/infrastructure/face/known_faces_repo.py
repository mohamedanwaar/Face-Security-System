"""Repository for the known_faces/ folder.

Owns the disk-I/O half of face recognition: enumerating files and
turning each one into a (name, encoding) pair. The recognizer adapter
calls into this repo and stays focused on the matching algorithm.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import List, Tuple

import cv2
import numpy as np

logger = logging.getLogger(__name__)

_IMAGE_EXTS = (".jpg", ".jpeg", ".png")


class KnownFacesRepo:
    """Loads face encodings from a directory of labeled images."""

    def __init__(self, folder: Path, face_recognition_module) -> None:
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self._fr = face_recognition_module  # actual ``face_recognition`` lib

    # ------------------------------------------------------------------
    def load_all(self) -> Tuple[List[np.ndarray], List[str]]:
        """Return ``(encodings, names)`` lists in parallel order."""
        encodings: List[np.ndarray] = []
        names: List[str] = []

        if self._fr is None:
            return encodings, names

        logger.info("Loading known faces from %s", self.folder)

        for filename in os.listdir(self.folder):
            if not filename.lower().endswith(_IMAGE_EXTS):
                continue
            filepath = self.folder / filename
            try:
                img = cv2.imread(str(filepath))
                if img is None:
                    logger.warning("Could not read image: %s", filename)
                    continue

                if img.shape[2] == 4:
                    rgb_img = cv2.cvtColor(img, cv2.COLOR_BGRA2RGB)
                else:
                    rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                rgb_img = np.array(rgb_img, dtype=np.uint8)

                file_encodings = self._fr.face_encodings(rgb_img)
                if not file_encodings:
                    logger.warning("No face detected in %s", filename)
                    continue

                encodings.append(file_encodings[0])
                # The legacy split-on-underscore convention is preserved so
                # files like ``john_2.jpg`` still resolve to ``john``.
                name = os.path.splitext(filename)[0].split("_")[0]
                names.append(name)
                logger.info("Loaded face: %s", name)

            except Exception:  # noqa: BLE001
                logger.exception("Error processing %s", filename)

        logger.info("Total known faces loaded: %d", len(names))
        return encodings, names
