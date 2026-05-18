"""Pure threat-level transition rules.

The original `detector.detect_frame` collapses all logic into a single
function that returns ``"SAFE"`` or ``"CRITICAL"``. This module restates
the same rules as pure functions over the domain types, so they can be
unit-tested in isolation (no opencv, no YOLO).
"""

from __future__ import annotations

from typing import Iterable

from .entities import Detection
from .enums import PersonStatus, ThreatLevel


def evaluate_frame_threat(detections: Iterable[Detection]) -> ThreatLevel:
    """Decide the overall threat level for a frame.

    Rules:
      - Any breach by an UNAUTHORIZED person => CRITICAL.
      - Else if any person is detected => WARNING.
      - Else SAFE.

    An authorized (face-recognized) person breaching the ROI does NOT
    escalate to CRITICAL — that is the whole point of the face-recognizer:
    family/staff are allowed in.
    """
    has_any_breach = False
    has_any_person = False

    for det in detections:
        has_any_person = True
        if det.is_breach and not det.person.is_authorized:
            has_any_breach = True
            break

    if has_any_breach:
        return ThreatLevel.CRITICAL
    if has_any_person:
        return ThreatLevel.WARNING
    return ThreatLevel.SAFE


def next_state(
    current: ThreatLevel,
    incoming: ThreatLevel,
) -> ThreatLevel:
    """Return the next threat level given the current and incoming reading.

    The legacy code is stateless across frames (each frame re-evaluates from
    scratch), so the transition is simply ``incoming``. Kept as a function so
    we have a single, testable place to extend (e.g. hysteresis, cooldown
    smoothing) without touching the service.
    """
    # Intentionally trivial — mirrors current behaviour. Tests assert all
    # nine transitions explicitly, locking this in.
    del current  # noqa: F841 — present for the future-hysteresis case
    return incoming


def status_for_detection(is_breach: bool, is_authorized: bool) -> PersonStatus:
    """Per-person status used to colour boxes in the GUI."""
    if is_breach and not is_authorized:
        return PersonStatus.CRITICAL
    if is_authorized:
        return PersonStatus.AUTHORIZED
    return PersonStatus.SAFE
