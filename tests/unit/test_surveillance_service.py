"""Surveillance-service unit tests — no webcam, no GPU, no internet.

Drives :class:`SurveillanceService` through a deterministic harness of
fakes and verifies the contract that matters: an "unknown person"
breach triggers exactly one Telegram alert per cooldown window.
"""

from __future__ import annotations

from typing import List, Tuple

import numpy as np

from fess.application.alert_dispatcher import AlertDispatcher
from fess.application.events import EventBus
from fess.application.surveillance_service import SurveillanceService
from fess.domain.entities import AlertEvent, Detection, Person
from fess.domain.enums import ThreatLevel
from fess.domain.value_objects import BoundingBox, Confidence, ROI


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------
class FakeClock:
    def __init__(self) -> None: self.t = 0.0
    def now(self) -> float: return self.t
    def advance(self, s: float) -> None: self.t += s


class FakeCamera:
    def __init__(self, frames: List[np.ndarray]) -> None:
        self._frames = list(frames)

    def read(self):
        if not self._frames:
            return None
        return self._frames.pop(0)

    def release(self) -> None: ...


class FakeDetector:
    """Returns a scripted list of detections per call."""
    def __init__(self, scripted: List[List[Detection]]) -> None:
        self._scripted = list(scripted)

    def detect(self, frame, roi):
        out = self._scripted.pop(0) if self._scripted else []
        return frame, out


class FakeNotifier:
    def __init__(self) -> None:
        self.calls: List[Tuple[str, str]] = []
        self._armed = True

    @property
    def is_online(self): return True

    @property
    def is_armed(self): return self._armed

    @is_armed.setter
    def is_armed(self, v): self._armed = bool(v)

    def start(self): ...
    def stop(self): ...
    def send_alert(self, image_path, message):
        self.calls.append((image_path, message))


class FakeAlarm:
    def __init__(self): self.played = 0
    def play(self): self.played += 1
    def stop(self): ...


class FakeRecorder:
    def __init__(self):
        self._on = False
        self.started_at = 0.0
        self.start_calls = 0
        self.stop_calls = 0
        self.frames_written = 0

    @property
    def is_recording(self): return self._on

    def start(self, frame):
        self._on = True
        self.start_calls += 1

    def write(self, frame): self.frames_written += 1

    def stop(self):
        self._on = False
        self.stop_calls += 1


class FakeSnapshotStore:
    def __init__(self): self.paths: List[str] = []
    def save(self, frame, label="alert"):
        p = f"/tmp/{label}_{len(self.paths)}.jpg"
        self.paths.append(p); return p


class FakeEventLog:
    def __init__(self): self.events: List[AlertEvent] = []
    def append(self, event): self.events.append(event)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _intruder_detection() -> Detection:
    return Detection(
        bbox=BoundingBox(0, 0, 10, 10),
        confidence=Confidence(0.95),
        person=Person(name="Unknown", is_authorized=False),
        is_breach=True,
    )


def _frame():
    return np.zeros((480, 640, 3), dtype=np.uint8)


def _build_service(*, n_frames: int, scripted: List[List[Detection]]):
    clock = FakeClock()
    camera = FakeCamera([_frame() for _ in range(n_frames)])
    detector = FakeDetector(scripted)
    notifier = FakeNotifier()
    alarm = FakeAlarm()
    recorder = FakeRecorder()
    snaps = FakeSnapshotStore()
    log = FakeEventLog()
    bus = EventBus()

    dispatcher = AlertDispatcher(
        notifier=notifier,
        snapshot_store=snaps,
        event_log=log,
        clock=clock,
        cooldown_seconds=30.0,
    )

    service = SurveillanceService(
        camera=camera,
        detector=detector,
        notifier=notifier,
        alarm=alarm,
        recorder=recorder,
        alert_dispatcher=dispatcher,
        event_bus=bus,
        roi=ROI.from_sequence([(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)]),
        clock=clock,
        overlay_renderer=None,
    )
    return service, clock, notifier, alarm, recorder, snaps, log, bus


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------
def test_safe_frame_emits_no_alert() -> None:
    service, _, notifier, alarm, recorder, _, log, _ = _build_service(
        n_frames=1, scripted=[[]]
    )
    service.process_once()
    assert notifier.calls == []
    assert alarm.played == 0
    assert recorder.start_calls == 0
    assert log.events == []


def test_unknown_breach_triggers_exactly_one_alert_per_cooldown() -> None:
    # Three consecutive breach frames, all within the cooldown window.
    service, clock, notifier, alarm, recorder, snaps, log, _ = _build_service(
        n_frames=3,
        scripted=[[_intruder_detection()] for _ in range(3)],
    )
    for _ in range(3):
        service.process_once()
        clock.advance(0.5)

    assert len(notifier.calls) == 1
    assert len(snaps.paths) == 1
    assert len(log.events) == 1
    assert alarm.played >= 1
    assert recorder.start_calls == 1


def test_second_alert_after_cooldown_expires() -> None:
    service, clock, notifier, *_ = _build_service(
        n_frames=2,
        scripted=[[_intruder_detection()], [_intruder_detection()]],
    )
    service.process_once()              # 1st alert at t=0
    clock.advance(31)                    # past cooldown
    service.process_once()              # 2nd alert allowed
    assert len(notifier.calls) == 2


def test_disarmed_blocks_alerts_even_on_critical() -> None:
    service, _, notifier, alarm, recorder, _, _, _ = _build_service(
        n_frames=1, scripted=[[_intruder_detection()]],
    )
    service.disarm()
    service.process_once()
    assert notifier.calls == []
    # Alarm + recorder are gated on ARMED in the service.
    assert alarm.played == 0
    assert recorder.start_calls == 0


def test_warning_does_not_dispatch_or_record() -> None:
    warning_det = Detection(
        bbox=BoundingBox(0, 0, 10, 10),
        confidence=Confidence(0.8),
        person=Person(name="Unknown", is_authorized=False),
        is_breach=False,
    )
    service, _, notifier, _, recorder, *_ = _build_service(
        n_frames=1, scripted=[[warning_det]]
    )
    service.process_once()
    assert notifier.calls == []
    assert recorder.start_calls == 0
