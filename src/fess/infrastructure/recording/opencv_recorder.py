"""OpenCV video recorder (concrete :class:`RecorderPort`).

Writes AVI clips named ``alert_YYYYmmdd_HHMMSS.avi`` to the same
logs/ folder the legacy code used.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

logger = logging.getLogger(__name__)


class OpenCVRecorder:
    """Records short video clips of security breaches."""

    def __init__(self, logs_dir: Path, fps: float = 20.0) -> None:
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.fps = float(fps)

        self._writer: Optional[cv2.VideoWriter] = None
        self.started_at: float = 0.0

    # ------------------------------------------------------------------
    @property
    def is_recording(self) -> bool:
        return self._writer is not None

    # ------------------------------------------------------------------
    def start(self, frame: np.ndarray) -> None:
        if self._writer is not None:
            return
        h, w = frame.shape[:2]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = self.logs_dir / f"alert_{timestamp}.avi"
        fourcc = cv2.VideoWriter_fourcc(*"XVID")
        try:
            self._writer = cv2.VideoWriter(str(filename), fourcc, self.fps, (w, h))
            self.started_at = time.time()
            logger.info("Started recording: %s", filename)
        except Exception:  # noqa: BLE001
            logger.exception("Failed to start recording")
            self._writer = None

    def write(self, frame: np.ndarray) -> None:
        if self._writer is None:
            return
        try:
            self._writer.write(frame)
        except Exception:  # noqa: BLE001
            logger.exception("Failed to write recorded frame")

    def stop(self) -> None:
        if self._writer is None:
            return
        try:
            self._writer.release()
        except Exception:  # noqa: BLE001
            logger.exception("Failed to release VideoWriter")
        finally:
            self._writer = None
            logger.info("Recording stopped.")
