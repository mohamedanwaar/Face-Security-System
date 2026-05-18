"""Threaded OpenCV camera — concrete :class:`CameraPort` adapter.

Same logic as the legacy ``ThreadedCamera`` class in ``main.py``: a
daemon thread keeps draining frames into a single-slot queue so the
caller (GUI / surveillance loop) always sees the freshest frame.
"""

from __future__ import annotations

import logging
import queue
import threading
import time
from typing import Optional, Union

import cv2
import numpy as np

logger = logging.getLogger(__name__)


class ThreadedOpenCVCamera:
    """A non-blocking webcam reader."""

    def __init__(
        self,
        src: Union[int, str] = 0,
        width: int = 1280,
        height: int = 720,
    ) -> None:
        self.src = src
        self.capture = cv2.VideoCapture(src)
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

        if not self.capture.isOpened():
            logger.error("Camera %s failed to open", src)

        self._q: queue.Queue = queue.Queue(maxsize=2)
        self._running = True
        self._thread = threading.Thread(target=self._reader, daemon=True)
        self._thread.start()

    # ------------------------------------------------------------------
    def _reader(self) -> None:
        while self._running:
            try:
                ret, frame = self.capture.read()
            except Exception:  # noqa: BLE001
                logger.exception("Camera.read raised")
                time.sleep(0.1)
                continue

            if not ret:
                logger.warning("Camera read failed")
                time.sleep(0.1)
                continue

            if not self._q.empty():
                try:
                    self._q.get_nowait()
                except queue.Empty:
                    pass
            self._q.put(frame)

    # ------------------------------------------------------------------
    def read(self) -> Optional[np.ndarray]:
        try:
            return self._q.get_nowait() if not self._q.empty() else None
        except queue.Empty:
            return None

    def release(self) -> None:
        self._running = False
        try:
            if self.capture.isOpened():
                self.capture.release()
        except Exception:  # noqa: BLE001
            logger.exception("Failed to release camera")
