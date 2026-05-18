"""Alert dispatch with cooldown + deduplication.

Lifts the ad-hoc ``time_since_last > self.alert_cooldown`` logic out of
``main.py``'s update loop and into a small, testable unit. The
:class:`ClockPort` is injected so unit tests can fast-forward without
``time.sleep``.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from ..domain.entities import AlertEvent
from ..domain.enums import ThreatLevel
from .ports import ClockPort, EventLogPort, NotifierPort, SnapshotStorePort

logger = logging.getLogger(__name__)


@dataclass
class DispatchDecision:
    """Outcome of an :py:meth:`AlertDispatcher.dispatch` call."""

    sent: bool
    reason: str
    event: Optional[AlertEvent] = None


class AlertDispatcher:
    """Owns the cooldown timer and routes CRITICAL events to outputs.

    Responsibilities (kept narrow, on purpose):
      * Decide whether *now* is far enough past the last alert.
      * Persist the snapshot via the SnapshotStorePort.
      * Hand off to the NotifierPort (Telegram).
      * Append to the event log.

    It does *not* touch the GUI, the alarm, or the recorder — those
    sit at the boundary between the surveillance service and the
    presentation layer.
    """

    def __init__(
        self,
        notifier: NotifierPort,
        snapshot_store: SnapshotStorePort,
        event_log: EventLogPort,
        clock: ClockPort,
        cooldown_seconds: float,
    ) -> None:
        self._notifier = notifier
        self._snapshot_store = snapshot_store
        self._event_log = event_log
        self._clock = clock
        self.cooldown_seconds = float(cooldown_seconds)
        # Negative-infinity sentinel so the first alert is never blocked
        # regardless of the clock's epoch. The legacy code accidentally
        # relied on time.time() returning a huge number for the same effect.
        self._last_alert_time: float = float("-inf")

    # ----- configuration ----------------------------------------------------
    def set_cooldown(self, seconds: float) -> None:
        self.cooldown_seconds = float(seconds)

    # ----- main entry point -------------------------------------------------
    def dispatch(self, threat_level: ThreatLevel, frame) -> DispatchDecision:
        """Try to send an alert for the given threat level + frame.

        Returns a :class:`DispatchDecision` that the caller can use to
        update statistics / GUI without re-implementing the rules.
        """
        if threat_level is not ThreatLevel.CRITICAL:
            return DispatchDecision(sent=False, reason="not_critical")

        if not self._notifier.is_armed:
            logger.debug("Alert NOT sent: System is DISARMED")
            return DispatchDecision(sent=False, reason="disarmed")

        now = self._clock.now()
        elapsed = now - self._last_alert_time
        if elapsed <= self.cooldown_seconds:
            # NOTE: do not log here — this runs every frame and floods the log.
            return DispatchDecision(sent=False, reason="cooldown")

        # ---- persist snapshot ------------------------------------------------
        try:
            snapshot_path = self._snapshot_store.save(frame, label="alert")
        except Exception:  # noqa: BLE001
            logger.exception("Failed to persist snapshot")
            return DispatchDecision(sent=False, reason="snapshot_failed")

        # ---- build event -----------------------------------------------------
        timestamp = datetime.now()
        message = (
            f"🚨 SECURITY BREACH 🚨\n"
            f"Time: {timestamp.strftime('%Y%m%d_%H%M%S')}\n"
            f"Threat Level: CRITICAL"
        )
        event = AlertEvent(
            timestamp=timestamp,
            threat_level=threat_level,
            message=message,
            snapshot_path=snapshot_path,
        )

        # ---- notify (best-effort; never raise) -------------------------------
        try:
            self._notifier.send_alert(snapshot_path, message)
        except Exception:  # noqa: BLE001
            logger.exception("Notifier failed to dispatch alert")

        # ---- record ----------------------------------------------------------
        try:
            self._event_log.append(event)
        except Exception:  # noqa: BLE001
            logger.exception("Event log append failed")

        self._last_alert_time = now
        return DispatchDecision(sent=True, reason="ok", event=event)
