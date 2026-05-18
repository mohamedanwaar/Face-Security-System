"""Domain enums — threat levels and system modes.

Pure values, no I/O. Comparable and hashable.
"""

from __future__ import annotations

from enum import Enum


class ThreatLevel(str, Enum):
    """Severity of the current scene.

    SAFE      — nothing of concern.
    WARNING   — person detected but not in restricted zone.
    CRITICAL  — breach: a tracked keypoint (face/hand) is inside the ROI.
    """

    SAFE = "SAFE"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class SystemMode(str, Enum):
    """Whether the system is actively reacting to threats.

    ARMED    — alerts, recording and siren are active on CRITICAL.
    DISARMED — passive monitoring only; no outgoing alerts.
    """

    ARMED = "ARMED"
    DISARMED = "DISARMED"


class PersonStatus(str, Enum):
    """Per-detection authorization status."""

    AUTHORIZED = "AUTHORIZED"
    UNKNOWN = "UNKNOWN"
    CRITICAL = "CRITICAL"
    SAFE = "SAFE"
