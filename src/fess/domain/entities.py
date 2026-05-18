"""Core domain entities.

These types describe what the system reasons about: detections, alerts,
the overall system state. They are framework-free dataclasses — no
numpy, no opencv, no telegram. Adapters translate raw inputs (frames,
YOLO results) into these entities before they cross into the
application/domain layers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Tuple

from .enums import PersonStatus, SystemMode, ThreatLevel
from .value_objects import BoundingBox, Confidence


@dataclass(frozen=True)
class Person:
    """An identified or unidentified person."""

    name: str = "Unknown"
    is_authorized: bool = False


@dataclass(frozen=True)
class Detection:
    """A single person detected in a frame.

    `track_id` is the tracker's persistent ID (-1 when unavailable).
    `is_breach` is True when at least one critical keypoint (face/wrist)
    is inside the ROI polygon.
    `breach_points` are the pixel coordinates of those keypoints.
    """

    bbox: BoundingBox
    confidence: Confidence
    track_id: int = -1
    person: Person = field(default_factory=Person)
    status: PersonStatus = PersonStatus.SAFE
    is_breach: bool = False
    breach_points: Tuple[Tuple[int, int], ...] = ()


@dataclass(frozen=True)
class AlertEvent:
    """A dispatched (or candidate) alert produced by the system."""

    timestamp: datetime
    threat_level: ThreatLevel
    message: str
    snapshot_path: Optional[str] = None


@dataclass(frozen=True)
class SystemState:
    """A snapshot of the system at one moment.

    Used by the GUI to render status/badges; updated atomically by the
    surveillance service.
    """

    mode: SystemMode = SystemMode.ARMED
    threat_level: ThreatLevel = ThreatLevel.SAFE
    total_detections: int = 0
    authorized_count: int = 0
    intruder_count: int = 0
    alerts_sent: int = 0
    is_recording: bool = False
    telegram_online: bool = False
    face_recognition_available: bool = False
