"""The core surveillance use-case.

Pulls a frame, runs detection, evaluates the threat level via the
state machine, dispatches alerts via :class:`AlertDispatcher`, drives
the recorder + alarm, and publishes events for the GUI.

Critically, this class knows nothing about cv2, ultralytics, telegram,
tkinter, or dlib — it talks only to the ports defined in
``application.ports``. That is what makes it unit-testable.
"""

from __future__ import annotations

import logging
import threading
from dataclasses import replace
from typing import Optional

import numpy as np

from ..domain.entities import Detection, SystemState
from ..domain.enums import SystemMode, ThreatLevel
from ..domain.state_machine import evaluate_frame_threat, next_state
from ..domain.value_objects import ROI
from .alert_dispatcher import AlertDispatcher
from .events import (
    EventBus,
    TOPIC_DETECTIONS,
    TOPIC_ERROR,
    TOPIC_FRAME,
    TOPIC_LOG,
    TOPIC_STATE,
)
from .ports import (
    AlarmPort,
    CameraPort,
    DetectorPort,
    NotifierPort,
    RecorderPort,
)

logger = logging.getLogger(__name__)

# Same magic numbers as the original main.py — kept here so the GUI
# can stay declarative.
RECORDING_MIN_SECONDS = 5
RECORDING_MAX_SECONDS = 10


class SurveillanceService:
    """Processes one frame at a time and emits events.

    The GUI calls :py:meth:`process_once` from its Tk timer (just like
    ``update_frame`` did originally). The service holds no Tk state and
    can equally well be driven from a worker thread in headless tests.
    """

    def __init__(
        self,
        camera: CameraPort,
        detector: DetectorPort,
        notifier: NotifierPort,
        alarm: AlarmPort,
        recorder: RecorderPort,
        alert_dispatcher: AlertDispatcher,
        event_bus: EventBus,
        roi: ROI,
        clock,
        overlay_renderer=None,
    ) -> None:
        self._camera = camera
        self._detector = detector
        self._notifier = notifier
        self._alarm = alarm
        self._recorder = recorder
        self._dispatcher = alert_dispatcher
        self._bus = event_bus
        self._roi = roi
        self._clock = clock
        # Optional ``Callable[[ndarray, *, armed, is_recording], ndarray]``.
        # Injected by the container so this layer doesn't import cv2.
        self._overlay_renderer = overlay_renderer

        self._state_lock = threading.Lock()
        self._state = SystemState(
            mode=SystemMode.ARMED,
            telegram_online=notifier.is_online if hasattr(notifier, "is_online") else False,
        )

        # Runtime knobs the settings tab can tweak.
        self.sound_enabled: bool = True

    # ------------------------------------------------------------------
    # Public state-control API used by the GUI
    # ------------------------------------------------------------------
    @property
    def state(self) -> SystemState:
        with self._state_lock:
            return self._state

    def arm(self) -> None:
        self._notifier.is_armed = True
        self._mutate_state(mode=SystemMode.ARMED)
        logger.info("System Armed via GUI")

    def disarm(self) -> None:
        self._notifier.is_armed = False
        self._mutate_state(mode=SystemMode.DISARMED)
        logger.info("System Disarmed via GUI")

    def set_sound_enabled(self, enabled: bool) -> None:
        self.sound_enabled = bool(enabled)

    def set_cooldown(self, seconds: float) -> None:
        self._dispatcher.set_cooldown(seconds)

    def set_confidence_threshold(self, value: float) -> None:
        # Forward to the detector if it supports it. We don't require it
        # in the protocol because the legacy YOLO adapter reads the
        # value from settings at construction time.
        set_conf = getattr(self._detector, "set_confidence_threshold", None)
        if callable(set_conf):
            set_conf(float(value))

    # ------------------------------------------------------------------
    # Main loop step
    # ------------------------------------------------------------------
    def process_once(self) -> Optional[np.ndarray]:
        """Run one full iteration of the surveillance loop.

        Returns the (annotated) frame so the GUI can render it. Returns
        ``None`` if no frame was available this tick.
        """
        try:
            frame = self._camera.read()
        except Exception:  # noqa: BLE001
            logger.exception("Camera.read() failed")
            self._bus.publish(TOPIC_ERROR, "Camera read failed")
            return None

        if frame is None:
            return None

        # ----- detect ---------------------------------------------------
        try:
            annotated, detections = self._detector.detect(frame, self._roi)
        except Exception:  # noqa: BLE001
            logger.exception("Detector failed")
            self._bus.publish(TOPIC_ERROR, "Detector failed")
            return frame

        # ----- threat level --------------------------------------------
        incoming = evaluate_frame_threat(detections)
        current_level = self.state.threat_level
        new_level = next_state(current_level, incoming)

        # ----- statistics ----------------------------------------------
        total = len(detections)
        authorized = sum(1 for d in detections if d.person.is_authorized)
        critical = sum(1 for d in detections if d.is_breach)

        self._mutate_state(
            threat_level=new_level,
            total_detections=self.state.total_detections + total,
            authorized_count=self.state.authorized_count + authorized,
            intruder_count=self.state.intruder_count + critical,
            is_recording=self._recorder.is_recording,
        )

        # ----- broadcast detections (for the log/UI) -------------------
        if detections:
            self._bus.publish(TOPIC_DETECTIONS, detections)
            self._publish_detection_logs(detections)

        # ----- react to CRITICAL ---------------------------------------
        if new_level is ThreatLevel.CRITICAL and self.state.mode is SystemMode.ARMED:
            self._react_to_critical(annotated)

        # ----- stop recording when safe enough -------------------------
        if new_level is not ThreatLevel.CRITICAL and self._recorder.is_recording:
            elapsed = self._clock.now() - getattr(self._recorder, "started_at", 0.0)
            if elapsed > RECORDING_MIN_SECONDS:
                self._safe(self._recorder.stop, "Recorder stop failed")

        # ----- stream frame to the GUI ---------------------------------
        if self._recorder.is_recording:
            self._safe(lambda: self._recorder.write(annotated), "Recorder write failed")
            elapsed = self._clock.now() - getattr(self._recorder, "started_at", 0.0)
            if elapsed > RECORDING_MAX_SECONDS:
                self._safe(self._recorder.stop, "Recorder stop failed")

        # Apply the status-bar overlay last so the GUI can render the frame
        # as-is without importing cv2 itself.
        if self._overlay_renderer is not None:
            try:
                annotated = self._overlay_renderer(
                    annotated,
                    armed=self.state.mode is SystemMode.ARMED,
                    is_recording=self._recorder.is_recording,
                )
            except Exception:  # noqa: BLE001
                logger.exception("Overlay renderer failed")

        self._bus.publish(TOPIC_FRAME, (annotated, new_level))
        return annotated

    # ------------------------------------------------------------------
    def _react_to_critical(self, frame: np.ndarray) -> None:
        # 1. Sound alarm (siren) — best-effort.
        if self.sound_enabled:
            self._safe(self._alarm.play, "Alarm play failed")

        # 2. Start recording the breach.
        if not self._recorder.is_recording:
            self._safe(lambda: self._recorder.start(frame), "Recorder start failed")

        # 3. Telegram + snapshot + event log (with cooldown).
        decision = self._dispatcher.dispatch(ThreatLevel.CRITICAL, frame)
        if decision.sent:
            self._mutate_state(alerts_sent=self.state.alerts_sent + 1)
            self._bus.publish(
                TOPIC_LOG,
                ("🚨 Sending Telegram alert with evidence photo...", "critical"),
            )
            logger.warning("CRITICAL SECURITY BREACH DETECTED!")
            if decision.event:
                self._bus.publish("alert", decision.event)

    # ------------------------------------------------------------------
    def _publish_detection_logs(self, detections: list[Detection]) -> None:
        for det in detections:
            if det.person.is_authorized:
                self._bus.publish(
                    TOPIC_LOG,
                    (f"Authorized person detected: {det.person.name}", "success"),
                )
            elif det.is_breach:
                self._bus.publish(
                    TOPIC_LOG,
                    ("INTRUDER ALERT - Unidentified person in restricted zone!",
                     "critical"),
                )

    # ------------------------------------------------------------------
    def _mutate_state(self, **changes) -> None:
        with self._state_lock:
            self._state = replace(self._state, **changes)
        self._bus.publish(TOPIC_STATE, self._state)

    @staticmethod
    def _safe(fn, message: str) -> None:
        try:
            fn()
        except Exception:  # noqa: BLE001
            logger.exception(message)
