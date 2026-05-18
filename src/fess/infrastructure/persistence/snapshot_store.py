"""Save evidence snapshots to the legacy logs/ directory.

Keeps the filename pattern (``alert_YYYYmmdd_HHMMSS.jpg``) that the
existing gallery view relies on.
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

logger = logging.getLogger(__name__)


class SnapshotStore:
    """Concrete :class:`SnapshotStorePort` writing JPEGs to disk."""

    def __init__(self, logs_dir: Path) -> None:
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    def save(self, frame: np.ndarray, label: str = "alert") -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{label}_{timestamp}.jpg"
        filepath = self.logs_dir / filename
        ok = cv2.imwrite(str(filepath), frame)
        if not ok:
            raise IOError(f"Failed to write snapshot to {filepath}")
        logger.info("Evidence saved: %s", filepath)
        return str(filepath)
