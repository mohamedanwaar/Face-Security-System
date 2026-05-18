# FESS Migration Guide — v1 → v2 (Clean Architecture refactor)

The behaviour visible at the GUI is **unchanged**. The folder layout
and import paths are not. Use the tables below to find anything that
moved.

## TL;DR

* `python main.py` still works.
* `run.bat` still works.
* `.env` keys (`TELEGRAM_TOKEN`, `CHAT_ID`, `CAMERA_INDEX`) still work.
* `known_faces/` and `logs/` folders still work.
* All new code lives under `src/fess/` in a layered structure
  (`domain`, `application`, `infrastructure`, `presentation`).

## File-by-file movement

| Old path | New path | Notes |
|---|---|---|
| `main.py` (1055 lines: GUI + camera + loop) | `main.py` (thin entry, ~25 lines) | The class moved to `src/fess/presentation/app.py`. |
| `main.py::ThreadedCamera` | `src/fess/infrastructure/camera/opencv_camera.py::ThreadedOpenCVCamera` | Same threading model. |
| `main.py::StatusBadge`, `StatCard` | `src/fess/presentation/widgets/status_badge.py` | Unchanged. |
| `main.py::PinDialog` | `src/fess/presentation/app.py::PinDialog` | PIN is now read from `FESS_PIN` env. |
| `main.py::update_frame()` loop | `src/fess/application/surveillance_service.py::SurveillanceService.process_once()` | No threading change. |
| `main.py::handle_detections()` | Split: alert decision in `application/alert_dispatcher.py`; reactions (siren, recorder) in `surveillance_service.py`. |
| `main.py::start/stop_recording()` | `src/fess/infrastructure/recording/opencv_recorder.py::OpenCVRecorder` | Same XVID filename pattern. |
| `main.py::display_frame()` | `src/fess/presentation/widgets/video_panel.py::VideoPanel.render()` | No cv2 — overlay is applied upstream by `infrastructure/rendering/overlay.py`. |
| `main.py::load_gallery_images()` | `src/fess/presentation/views/gallery_view.py::GalleryView.refresh()` | Same glob, same path. |
| `main.py::capture_new_face()` | `src/fess/presentation/views/settings_view.py::SettingsView._capture_new_face()` (cv2 write moved into `face_recognizer.save_known_face`). |
| `src/config.py` | `src/fess/config/settings.py` | Single typed `Settings` dataclass. `loguru` replaced by stdlib `logging` (see `src/fess/logging_setup.py`). |
| `src/detector.py` | `src/fess/infrastructure/detection/yolov8_detector.py` | Identical YOLOv8-pose logic; returns `Detection` dataclasses instead of dicts. |
| `src/face_auth.py::FaceAuthenticator` | Split into `src/fess/infrastructure/face/dlib_recognizer.py` (matching) + `known_faces_repo.py` (file I/O). A `null_recognizer.py` is used when dlib is missing. |
| `src/notifier.py::TelegramBot` | `src/fess/infrastructure/notification/telegram_notifier.py::TelegramNotifier` | Same threading + asyncio model. |
| (none) | `src/fess/domain/{entities,enums,value_objects,state_machine}.py` | New: pure types + threat-level rules. |
| (none) | `src/fess/application/ports.py` | New: Protocols for camera/detector/notifier/alarm/recorder/clock/eventbus. |
| (none) | `src/fess/application/alert_dispatcher.py` | New: cooldown + dedup, injectable clock. |
| (none) | `src/fess/application/events.py` | New: tiny pub/sub bus. |
| (none) | `src/fess/container.py` | New: composition root — the only file that imports from every layer. |
| (none) | `tests/unit/test_state_machine.py` | New unit tests. |
| (none) | `tests/unit/test_alert_dispatcher.py` | New unit tests. |
| (none) | `tests/unit/test_surveillance_service.py` | New unit tests with FakeCamera/FakeDetector/FakeNotifier. |

## Configuration changes

| Old (`src/config.py`) | New (`src/fess/config/settings.py`) |
|---|---|
| Top-level constants imported all over the code | One immutable `Settings` dataclass returned by `load_settings()`. |
| `TELEGRAM_TOKEN`, `CHAT_ID`, `CAMERA_INDEX` | Same env vars; new ones below are optional. |
| `ROI_POINTS` hard-coded in module | `settings.roi_points` (same default values). |
| `CONFIDENCE_THRESHOLD = 0.6` | env `CONFIDENCE_THRESHOLD`, default `0.6`. |
| `ALERT_COOLDOWN = 30` | env `ALERT_COOLDOWN`, default `30`. |
| (none) | env `CAMERA_WIDTH`, `CAMERA_HEIGHT`, `MODEL_PATH`, `SIREN_FILE`, `FESS_PIN`, `LOG_LEVEL`. |

## Naming deviation from the original spec

* `infrastructure/alarm/pygame_alarm.py` is implemented as
  `winsound_alarm.py`. The legacy code uses `winsound` (Windows stdlib),
  not pygame; renaming the module after the actual library keeps the
  promise of "don't change any logic". Rename it if you prefer matching
  the original spec — the class name (`WinsoundAlarm`) is the only
  reference outside the file.

## Running tests

```bash
pip install pytest
pytest tests/unit -v
```

The unit tests use only fakes (no webcam, GPU, network) and finish in
well under five seconds. The integration test under `tests/integration`
is auto-skipped when `yolov8n-pose.pt` is missing.

## Common upgrade gotchas

1. **`loguru` is gone.** The codebase now uses stdlib `logging` via
   `fess.logging_setup.configure_logging`. Custom log calls in your
   forks should switch from `from loguru import logger` to
   `import logging; logger = logging.getLogger(__name__)`.
2. **`from src.config import …`** must become
   `from fess.config.settings import load_settings`.
3. **No top-level constants.** `ROI_POINTS`, `ALERT_COOLDOWN` etc. are
   fields on the `Settings` instance built by `build_container()`.
