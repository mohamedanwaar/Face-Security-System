"""Frame-overlay rendering using cv2.

Lives in infrastructure so the GUI stays free of cv2/ultralytics
imports. The surveillance service calls into this module before
publishing a frame.
"""

from __future__ import annotations

from datetime import datetime

import cv2
import numpy as np


def draw_status_overlay(
    frame: np.ndarray, *, armed: bool, is_recording: bool
) -> np.ndarray:
    """Stamp the live ARMED/STANDBY banner, REC dot and timestamp onto
    a frame in-place. Returns the same frame for chaining."""
    h, w = frame.shape[:2]

    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, 60), (10, 14, 39), -1)
    cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

    status_text = "● ARMED" if armed else "○ STANDBY"
    status_color = (0, 230, 118) if armed else (144, 164, 174)
    cv2.putText(
        frame, status_text, (20, 38),
        cv2.FONT_HERSHEY_SIMPLEX, 0.9, status_color, 2, cv2.LINE_AA,
    )

    if is_recording:
        cv2.circle(frame, (w - 300, 30), 10, (0, 0, 255), -1)
        cv2.putText(
            frame, "REC", (w - 280, 38),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2,
        )

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cv2.putText(
        frame, timestamp, (w - 250, 38),
        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (176, 190, 197), 1, cv2.LINE_AA,
    )
    return frame
