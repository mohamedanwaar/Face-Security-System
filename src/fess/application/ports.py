"""Application ports — the seam between use-cases and the outside world.

Every external dependency (camera, model, telegram, disk, clock, …) is
expressed as a ``typing.Protocol`` here. Use-cases (and the GUI) accept
these protocols; concrete adapters live in ``fess.infrastructure``.

Why Protocols and not ABCs:
  * No inheritance required — adapters can be plain classes.
  * Test fakes are trivially type-compatible.
  * Keeps a strict one-way dependency: infrastructure depends on
    application, never the reverse.

Frames are passed across the boundary as ``numpy.ndarray`` because the
opencv pipeline is the single source of truth for image data. We treat
numpy as a "transport primitive" rather than a framework dependency.
"""

from __future__ import annotations

from typing import Any, Iterable, Optional, Protocol, Tuple, runtime_checkable

import numpy as np

from ..domain.entities import AlertEvent, Detection
from ..domain.value_objects import ROI


# ---------------------------------------------------------------------------
# Camera
# ---------------------------------------------------------------------------
@runtime_checkable
class CameraPort(Protocol):
    """A non-blocking source of frames."""

    def read(self) -> Optional[np.ndarray]:
        """Return the latest frame (BGR), or ``None`` if nothing available."""

    def release(self) -> None:
        """Release all underlying resources."""


# ---------------------------------------------------------------------------
# Detector
# ---------------------------------------------------------------------------
@runtime_checkable
class DetectorPort(Protocol):
    """Person detection + ROI breach analysis.

    Implementations annotate the frame in-place (drawing boxes, ROI,
    labels) and return the list of :class:`Detection` they produced.
    """

    def detect(
        self,
        frame: np.ndarray,
        roi: ROI,
    ) -> Tuple[np.ndarray, list[Detection]]:
        """Return the annotated frame and the detections found in it."""


# ---------------------------------------------------------------------------
# Face recognition
# ---------------------------------------------------------------------------
@runtime_checkable
class FaceRecognizerPort(Protocol):
    """Identifies a face inside a bounding box, if possible."""

    @property
    def is_available(self) -> bool:
        """``False`` when the underlying library (dlib) is missing."""

    def identify(self, frame: np.ndarray, bbox: Tuple[int, int, int, int]) -> str:
        """Return the matched name, or ``"Unknown"``."""

    def refresh(self) -> None:
        """Reload known faces from the backing store."""

    def save_known_face(self, frame: np.ndarray, name: str) -> str:
        """Persist ``frame`` to the known-faces folder and refresh.

        Returns the absolute path written.
        """


# ---------------------------------------------------------------------------
# Notifier (Telegram, etc.)
# ---------------------------------------------------------------------------
@runtime_checkable
class NotifierPort(Protocol):
    """Sends out-of-band alerts."""

    @property
    def is_online(self) -> bool: ...

    @property
    def is_armed(self) -> bool: ...

    @is_armed.setter
    def is_armed(self, value: bool) -> None: ...

    def start(self) -> None: ...

    def stop(self) -> None: ...

    def send_alert(self, image_path: str, message: str) -> None: ...


# ---------------------------------------------------------------------------
# Alarm (siren)
# ---------------------------------------------------------------------------
@runtime_checkable
class AlarmPort(Protocol):
    """Plays an audible alarm. Best-effort, must never raise."""

    def play(self) -> None: ...

    def stop(self) -> None: ...


# ---------------------------------------------------------------------------
# Recorder
# ---------------------------------------------------------------------------
@runtime_checkable
class RecorderPort(Protocol):
    """Writes video clips to disk."""

    @property
    def is_recording(self) -> bool: ...

    def start(self, frame: np.ndarray) -> None: ...

    def write(self, frame: np.ndarray) -> None: ...

    def stop(self) -> None: ...


# ---------------------------------------------------------------------------
# Snapshot store + event log
# ---------------------------------------------------------------------------
@runtime_checkable
class SnapshotStorePort(Protocol):
    """Persists evidence images and returns the absolute path written."""

    def save(self, frame: np.ndarray, label: str = "alert") -> str: ...


@runtime_checkable
class EventLogPort(Protocol):
    """Append-only structured log of alerts."""

    def append(self, event: AlertEvent) -> None: ...


# ---------------------------------------------------------------------------
# Clock — injected so tests can fast-forward
# ---------------------------------------------------------------------------
@runtime_checkable
class ClockPort(Protocol):
    def now(self) -> float:
        """Monotonic wall-clock-ish seconds (compatible with ``time.time``)."""


# ---------------------------------------------------------------------------
# Event bus (observer)
# ---------------------------------------------------------------------------
@runtime_checkable
class EventBusPort(Protocol):
    """In-process pub/sub used to push events from the service to the GUI."""

    def publish(self, topic: str, payload: Any) -> None: ...

    def subscribe(self, topic: str, handler: Any) -> None: ...


__all__ = [
    "AlarmPort",
    "CameraPort",
    "ClockPort",
    "DetectorPort",
    "EventBusPort",
    "EventLogPort",
    "FaceRecognizerPort",
    "NotifierPort",
    "RecorderPort",
    "SnapshotStorePort",
]
