"""Unit tests for AlertDispatcher — cooldown + dedup + disarmed."""

from __future__ import annotations

from typing import List, Tuple

import numpy as np

from fess.application.alert_dispatcher import AlertDispatcher
from fess.domain.entities import AlertEvent
from fess.domain.enums import ThreatLevel


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------
class FakeClock:
    def __init__(self, t: float = 0.0) -> None:
        self.t = t

    def now(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += seconds


class FakeNotifier:
    def __init__(self, armed: bool = True) -> None:
        self.calls: List[Tuple[str, str]] = []
        self._is_armed = armed

    @property
    def is_online(self) -> bool: return True

    @property
    def is_armed(self) -> bool: return self._is_armed

    @is_armed.setter
    def is_armed(self, value: bool) -> None: self._is_armed = bool(value)

    def start(self) -> None: ...
    def stop(self) -> None: ...

    def send_alert(self, image_path: str, message: str) -> None:
        self.calls.append((image_path, message))


class FakeSnapshotStore:
    def __init__(self) -> None:
        self.saved: List[str] = []

    def save(self, frame: np.ndarray, label: str = "alert") -> str:
        path = f"/tmp/{label}_{len(self.saved)}.jpg"
        self.saved.append(path)
        return path


class FakeEventLog:
    def __init__(self) -> None:
        self.appended: List[AlertEvent] = []

    def append(self, event: AlertEvent) -> None:
        self.appended.append(event)


def _build_dispatcher(cooldown=30.0, armed=True):
    clock = FakeClock()
    notifier = FakeNotifier(armed=armed)
    snaps = FakeSnapshotStore()
    log = FakeEventLog()
    dispatcher = AlertDispatcher(
        notifier=notifier,
        snapshot_store=snaps,
        event_log=log,
        clock=clock,
        cooldown_seconds=cooldown,
    )
    return dispatcher, clock, notifier, snaps, log


def _frame() -> np.ndarray:
    return np.zeros((100, 100, 3), dtype=np.uint8)


# ---------------------------------------------------------------------------
def test_first_critical_dispatch_sends_and_records() -> None:
    d, _, notifier, snaps, log = _build_dispatcher()

    decision = d.dispatch(ThreatLevel.CRITICAL, _frame())

    assert decision.sent is True
    assert decision.reason == "ok"
    assert len(notifier.calls) == 1
    assert len(snaps.saved) == 1
    assert len(log.appended) == 1


def test_non_critical_never_dispatched() -> None:
    d, _, notifier, _, _ = _build_dispatcher()

    assert d.dispatch(ThreatLevel.WARNING, _frame()).sent is False
    assert d.dispatch(ThreatLevel.SAFE, _frame()).sent is False
    assert notifier.calls == []


def test_disarmed_blocks_alert() -> None:
    d, _, notifier, _, _ = _build_dispatcher(armed=False)
    decision = d.dispatch(ThreatLevel.CRITICAL, _frame())
    assert decision.sent is False
    assert decision.reason == "disarmed"
    assert notifier.calls == []


def test_cooldown_dedups_within_window() -> None:
    d, clock, notifier, _, _ = _build_dispatcher(cooldown=30.0)

    assert d.dispatch(ThreatLevel.CRITICAL, _frame()).sent is True
    # Still within cooldown — no second alert.
    clock.advance(10)
    decision = d.dispatch(ThreatLevel.CRITICAL, _frame())
    assert decision.sent is False
    assert decision.reason == "cooldown"
    assert len(notifier.calls) == 1


def test_cooldown_expires_and_allows_next_alert() -> None:
    d, clock, notifier, _, _ = _build_dispatcher(cooldown=30.0)

    assert d.dispatch(ThreatLevel.CRITICAL, _frame()).sent is True
    clock.advance(31)
    assert d.dispatch(ThreatLevel.CRITICAL, _frame()).sent is True
    assert len(notifier.calls) == 2


def test_set_cooldown_updates_window() -> None:
    d, clock, notifier, _, _ = _build_dispatcher(cooldown=60.0)
    assert d.dispatch(ThreatLevel.CRITICAL, _frame()).sent is True
    clock.advance(15)
    assert d.dispatch(ThreatLevel.CRITICAL, _frame()).sent is False

    d.set_cooldown(5.0)
    clock.advance(1)
    # Now 16s since first alert > 5s — should send again.
    assert d.dispatch(ThreatLevel.CRITICAL, _frame()).sent is True
    assert len(notifier.calls) == 2
