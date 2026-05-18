"""Unit tests for the threat-level state machine.

Pure domain logic — no opencv, no YOLO, no GPU, no network. Should
run in well under a second.
"""

from __future__ import annotations

from fess.domain.entities import Detection, Person
from fess.domain.enums import PersonStatus, ThreatLevel
from fess.domain.state_machine import (
    evaluate_frame_threat,
    next_state,
    status_for_detection,
)
from fess.domain.value_objects import BoundingBox, Confidence


def _det(*, is_breach: bool, authorized: bool = False) -> Detection:
    return Detection(
        bbox=BoundingBox(0, 0, 10, 10),
        confidence=Confidence(0.9),
        person=Person(name=("john" if authorized else "Unknown"),
                      is_authorized=authorized),
        is_breach=is_breach,
        status=PersonStatus.SAFE,
    )


# ---------------------------------------------------------------------------
# evaluate_frame_threat
# ---------------------------------------------------------------------------
def test_safe_when_no_detections() -> None:
    assert evaluate_frame_threat([]) is ThreatLevel.SAFE


def test_warning_when_person_outside_roi() -> None:
    assert evaluate_frame_threat([_det(is_breach=False)]) is ThreatLevel.WARNING


def test_critical_when_any_breach() -> None:
    dets = [_det(is_breach=False), _det(is_breach=True)]
    assert evaluate_frame_threat(dets) is ThreatLevel.CRITICAL


def test_critical_dominates_authorized() -> None:
    # An UNAUTHORIZED breach next to a calm authorized person => CRITICAL.
    dets = [_det(is_breach=False, authorized=True), _det(is_breach=True)]
    assert evaluate_frame_threat(dets) is ThreatLevel.CRITICAL


def test_authorized_person_breaching_is_not_critical() -> None:
    # The whole point of face recognition: an authorized person breaching
    # the ROI should NOT trigger CRITICAL. Family is allowed inside.
    dets = [_det(is_breach=True, authorized=True)]
    assert evaluate_frame_threat(dets) is ThreatLevel.WARNING


def test_mixed_authorized_breaching_and_unknown_safe_is_warning() -> None:
    # Authorized person breaches, unknown is calm outside ROI → WARNING only.
    dets = [
        _det(is_breach=True, authorized=True),
        _det(is_breach=False, authorized=False),
    ]
    assert evaluate_frame_threat(dets) is ThreatLevel.WARNING


# ---------------------------------------------------------------------------
# next_state — every transition must be deterministic and pure.
# ---------------------------------------------------------------------------
def test_all_nine_transitions() -> None:
    levels = [ThreatLevel.SAFE, ThreatLevel.WARNING, ThreatLevel.CRITICAL]
    for current in levels:
        for incoming in levels:
            assert next_state(current, incoming) is incoming


# ---------------------------------------------------------------------------
# status_for_detection
# ---------------------------------------------------------------------------
def test_status_for_authorized_no_breach() -> None:
    assert status_for_detection(is_breach=False, is_authorized=True) is PersonStatus.AUTHORIZED


def test_status_for_unknown_no_breach() -> None:
    assert status_for_detection(is_breach=False, is_authorized=False) is PersonStatus.SAFE


def test_status_for_unknown_breach_is_critical() -> None:
    assert status_for_detection(is_breach=True, is_authorized=False) is PersonStatus.CRITICAL


def test_status_for_authorized_breach_is_authorized() -> None:
    # Even with a breach, an authorized person stays AUTHORIZED.
    assert status_for_detection(is_breach=True, is_authorized=True) is PersonStatus.AUTHORIZED
