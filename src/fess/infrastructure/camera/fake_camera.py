"""In-memory camera used by unit tests."""

from __future__ import annotations

from collections import deque
from typing import Deque, Optional

import numpy as np


class FakeCamera:
    """Returns frames from a preloaded deque, then ``None``.

    Useful for surveillance-service tests — wire it up with a few
    blank frames, then assert the service handled them correctly.
    """

    def __init__(self, frames: Optional[list] = None) -> None:
        self._frames: Deque[Optional[np.ndarray]] = deque(frames or [])
        self.released = False

    def read(self) -> Optional[np.ndarray]:
        if not self._frames:
            return None
        return self._frames.popleft()

    def push(self, frame: np.ndarray) -> None:
        self._frames.append(frame)

    def release(self) -> None:
        self.released = True
