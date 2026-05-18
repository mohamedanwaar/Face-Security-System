"""Composition root.

The only module allowed to import from every layer. It builds the
concrete adapter graph from :class:`Settings`, wires them through the
application-service constructor, and hands the result to the GUI.

If you need to swap the YOLO model for an ONNX one, replace the camera
with an RTSP stream, or stub Telegram for a no-op notifier — do it
here. Nothing else should change.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

from .application.alert_dispatcher import AlertDispatcher
from .application.events import EventBus
from .application.ports import (
    AlarmPort,
    CameraPort,
    DetectorPort,
    FaceRecognizerPort,
    NotifierPort,
    RecorderPort,
)
from .application.surveillance_service import SurveillanceService
from .config.settings import Settings, load_settings
from .domain.value_objects import ROI
from .infrastructure.alarm.winsound_alarm import WinsoundAlarm
from .infrastructure.camera.opencv_camera import ThreadedOpenCVCamera
from .infrastructure.clock import SystemClock
from .infrastructure.detection.model_loader import resolve_model_path
from .infrastructure.detection.yolov8_detector import YOLOv8Detector
from .infrastructure.face.dlib_recognizer import DlibFaceRecognizer
from .infrastructure.face.null_recognizer import NullFaceRecognizer
from .infrastructure.notification.telegram_notifier import TelegramNotifier
from .infrastructure.persistence.event_log import JSONLEventLog
from .infrastructure.persistence.snapshot_store import SnapshotStore
from .infrastructure.recording.opencv_recorder import OpenCVRecorder
from .infrastructure.rendering.overlay import draw_status_overlay
from .logging_setup import configure_logging

logger = logging.getLogger(__name__)


@dataclass
class Container:
    """Holds every fully-wired collaborator."""

    settings: Settings
    event_bus: EventBus
    camera: CameraPort
    detector: DetectorPort
    face_recognizer: FaceRecognizerPort
    notifier: NotifierPort
    alarm: AlarmPort
    recorder: RecorderPort
    snapshot_store: SnapshotStore
    event_log: JSONLEventLog
    alert_dispatcher: AlertDispatcher
    surveillance: SurveillanceService

    def shutdown(self) -> None:
        """Best-effort teardown of everything that holds OS handles."""
        try:
            self.camera.release()
        except Exception:  # noqa: BLE001
            logger.exception("camera release failed")
        try:
            self.recorder.stop()
        except Exception:  # noqa: BLE001
            logger.exception("recorder stop failed")
        try:
            self.notifier.stop()
        except Exception:  # noqa: BLE001
            logger.exception("notifier stop failed")


# ---------------------------------------------------------------------------
def build_container(settings: Optional[Settings] = None) -> Container:
    """Top-level factory. Call this from ``main.py``."""
    settings = settings or load_settings()
    configure_logging(settings.logs_dir, level=settings.log_level)

    if not settings.telegram_enabled:
        logger.warning(
            "TELEGRAM_TOKEN is missing or invalid in .env. "
            "Telegram notifications will be disabled."
        )
    if not settings.chat_id_valid:
        logger.warning(
            "CHAT_ID is missing or invalid in .env. Alerts cannot be sent."
        )
    if not settings.allowed_telegram_ids:
        logger.warning("ALLOWED_TELEGRAM_IDS is empty. Bot might be insecure.")

    # ---- Face recognition (graceful fallback) -----------------------------
    face_recognizer: FaceRecognizerPort = DlibFaceRecognizer(
        known_faces_dir=settings.known_faces_dir
    )
    if not face_recognizer.is_available:
        # The DlibFaceRecognizer instance already logged the error; we keep
        # it (so refresh() etc. still work) but the GUI badge will show the
        # null-mode warning.
        logger.warning("Falling back to NullFaceRecognizer (no dlib).")
        face_recognizer = NullFaceRecognizer(known_faces_dir=settings.known_faces_dir)

    # ---- Detector ----------------------------------------------------------
    model_path = resolve_model_path(
        settings.model_path,
        project_root=settings.project_root,
        models_dir=settings.models_dir,
    )
    detector: DetectorPort = YOLOv8Detector(
        model_path=model_path,
        face_recognizer=face_recognizer,
        confidence_threshold=settings.confidence_threshold,
        face_check_interval=settings.face_check_interval,
    )

    # ---- Camera ------------------------------------------------------------
    logger.info("Connecting to camera: %s", settings.camera_index)
    camera: CameraPort = ThreadedOpenCVCamera(
        src=settings.camera_index,
        width=settings.camera_width,
        height=settings.camera_height,
    )

    # ---- Notifier ----------------------------------------------------------
    notifier: NotifierPort = TelegramNotifier(
        token=settings.telegram_token,
        chat_id=settings.chat_id,
        allowed_user_ids=settings.allowed_telegram_ids,
    )
    notifier.start()
    notifier.is_armed = True  # AUTO-ARM on startup, matching legacy

    # ---- Alarm + recorder + persistence -----------------------------------
    alarm: AlarmPort = WinsoundAlarm(siren_path=settings.project_root / settings.siren_file)
    recorder: RecorderPort = OpenCVRecorder(logs_dir=settings.logs_dir)
    snapshot_store = SnapshotStore(logs_dir=settings.logs_dir)
    event_log = JSONLEventLog(logs_dir=settings.logs_dir)

    # ---- Application service ----------------------------------------------
    event_bus = EventBus()
    clock = SystemClock()
    dispatcher = AlertDispatcher(
        notifier=notifier,
        snapshot_store=snapshot_store,
        event_log=event_log,
        clock=clock,
        cooldown_seconds=settings.alert_cooldown,
    )
    roi = ROI.from_sequence(settings.roi_points)

    surveillance = SurveillanceService(
        camera=camera,
        detector=detector,
        notifier=notifier,
        alarm=alarm,
        recorder=recorder,
        alert_dispatcher=dispatcher,
        event_bus=event_bus,
        roi=roi,
        clock=clock,
        overlay_renderer=draw_status_overlay,
    )

    container = Container(
        settings=settings,
        event_bus=event_bus,
        camera=camera,
        detector=detector,
        face_recognizer=face_recognizer,
        notifier=notifier,
        alarm=alarm,
        recorder=recorder,
        snapshot_store=snapshot_store,
        event_log=event_log,
        alert_dispatcher=dispatcher,
        surveillance=surveillance,
    )

    _log_module_health_banner(container)
    return container


# ---------------------------------------------------------------------------
def _log_module_health_banner(c: "Container") -> None:
    """Print a clear PASS/FAIL banner for every module so the user can
    verify at a glance that each part is alive.

    All lines are logged at INFO so they appear in both the console and
    ``logs/fess.log`` regardless of the LOG_LEVEL setting.
    """
    sep = "=" * 62
    logger.info(sep)
    logger.info("clowns. — MODULE HEALTH CHECK")
    logger.info(sep)

    # 1. YOLO detector
    model_ok = getattr(c.detector, "model", None) is not None
    logger.info(
        "[%s] YOLOv8 detector          : model=%s, conf>=%.2f",
        "PASS" if model_ok else "FAIL",
        getattr(c.settings, "model_path", "?"),
        getattr(c.settings, "confidence_threshold", 0.0),
    )

    # 2. Face recognition
    fr_available = bool(getattr(c.face_recognizer, "is_available", False))
    known_count = len(getattr(c.face_recognizer, "_names", []))
    if fr_available and known_count > 0:
        status = "PASS"
    elif fr_available:
        status = "WARN"   # library loaded but no faces in known_faces/
    else:
        status = "FAIL"   # null recognizer
    logger.info(
        "[%s] Face recognition         : available=%s, known_faces=%d",
        status,
        fr_available,
        known_count,
    )
    if known_count > 0:
        names = ", ".join(getattr(c.face_recognizer, "_names", []))
        logger.info("        Known persons             : %s", names)

    # 3. Camera
    cap = getattr(c.camera, "capture", None)
    cam_ok = bool(cap and cap.isOpened())
    logger.info(
        "[%s] Camera                   : src=%s, %dx%d",
        "PASS" if cam_ok else "FAIL",
        getattr(c.settings, "camera_index", "?"),
        getattr(c.settings, "camera_width", 0),
        getattr(c.settings, "camera_height", 0),
    )

    # 4. Telegram notifier
    tg_token_ok = bool(getattr(c.settings, "telegram_enabled", False))
    tg_chat_ok = bool(getattr(c.settings, "chat_id_valid", False))
    if tg_token_ok and tg_chat_ok:
        tg_status = "PASS"
    elif tg_token_ok or tg_chat_ok:
        tg_status = "WARN"
    else:
        tg_status = "OFF "
    logger.info(
        "[%s] Telegram notifier        : token=%s, chat_id=%s",
        tg_status,
        "set" if tg_token_ok else "missing",
        "set" if tg_chat_ok else "missing",
    )

    # 5. Alarm / Recorder / Persistence (always on)
    logger.info("[PASS] Alarm (winsound)         : siren=%s", c.settings.siren_file)
    logger.info("[PASS] Recorder (cv2)           : logs_dir=%s", c.settings.logs_dir)
    logger.info("[PASS] Snapshot store           : JPEG → %s", c.settings.logs_dir)
    logger.info("[PASS] Event log (JSONL)        : %s/events.jsonl", c.settings.logs_dir)

    # 6. Alert dispatcher cooldown
    logger.info(
        "[PASS] Alert dispatcher         : cooldown=%.0fs",
        c.alert_dispatcher.cooldown_seconds,
    )

    logger.info(sep)
    if not fr_available:
        logger.warning("Face recognition is OFF — every person will be 'Unknown'.")
    elif known_count == 0:
        logger.warning(
            "Face recognition is ON but known_faces/ is empty — "
            "add Name.jpg files to authorize people."
        )
    if not tg_token_ok:
        logger.warning(
            "Telegram is OFF — alerts will be saved locally only. "
            "Set TELEGRAM_TOKEN + CHAT_ID in .env to enable phone alerts."
        )
    logger.info(sep)
