# Falcon Eye Security System — Full Documentation

A deep, file-by-file walkthrough of the v2 (Clean Architecture) build.

---

## Table of Contents

1. [How to run it](#1-how-to-run-it)
2. [What FESS is](#2-what-fess-is)
3. [Architecture in one picture](#3-architecture-in-one-picture)
4. [Complete directory tree](#4-complete-directory-tree)
5. [Domain layer — pure types and rules](#5-domain-layer)
6. [Application layer — ports and use-cases](#6-application-layer)
7. [Infrastructure layer — concrete adapters](#7-infrastructure-layer)
8. [Presentation layer — the GUI](#8-presentation-layer)
9. [Config, logging, container](#9-config-logging-container)
10. [The runtime in motion (frame-by-frame)](#10-the-runtime-in-motion)
11. [Threading model](#11-threading-model)
12. [Configuration reference (.env)](#12-configuration-reference)
13. [Tests](#13-tests)
14. [How to extend the system](#14-how-to-extend-the-system)
15. [Troubleshooting](#15-troubleshooting)
16. [FAQ](#16-faq)

---

## 1. How to run it

### One-liner (Windows)

```bat
run.bat
```

Double-click `run.bat` in File Explorer, or run it from a terminal. That's it.

**What `run.bat` does, in order**:

1. Verifies Python is on `PATH` (fails with a clear message otherwise).
2. Creates `.venv\` if missing.
3. Activates the venv.
4. Upgrades pip.
5. Installs core deps: `ultralytics`, `opencv-python`, `python-telegram-bot`, `python-dotenv`, `customtkinter`, `Pillow`, `numpy`.
6. Best-effort installs `dlib` + `face_recognition`. If the C++ build tools are missing it prints a `[WARN]`, skips, and continues — the app runs in null-recognizer mode.
7. Copies `.env.example` → `.env` if no `.env` exists.
8. Launches the GUI (`python main.py`).

**First run** takes 2–10 minutes (downloading PyTorch + ultralytics weights). **Every subsequent run** is a few seconds — pip skips already-installed packages and the venv is reused.

### Manual (any OS)

```bash
# 1. Create + activate a venv
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

# 2. Install dependencies
pip install -r requirements.txt
# Optional, for face recognition:
pip install cmake dlib face_recognition

# 3. Configure
copy .env.example .env          # Windows
# cp .env.example .env          # macOS / Linux
# … then edit .env to add TELEGRAM_TOKEN, CHAT_ID, etc.

# 4. Run
python main.py
# or, since the package exposes a __main__:
python -m fess
```

### Running the tests

```bash
pip install pytest
pytest tests/unit -v
```

Unit tests use only fakes — **no webcam, no GPU, no internet, no model weights** — and complete in under a second. The integration test under `tests/integration/` auto-skips when the YOLO weights are missing.

### Using the GUI

1. The first window is a **PIN dialog**. Default PIN is `1234`. Override with `FESS_PIN` in `.env`.
2. After unlock the dashboard opens maximized. The system is **auto-armed**.
3. **Controls tab**: ARM / DISARM / EXIT buttons, live stats, activity log.
4. **Gallery tab**: thumbnails of the 20 most recent snapshots in `logs/`.
5. **Settings tab**: siren toggle, sensitivity slider, alert cooldown, and a "Capture & Add" face capture.
6. Press **Escape** to leave fullscreen if you maximized it.

### Adding authorized faces

Two ways, equivalent:

* **Manual** — drop `John.jpg` (or `.jpeg` / `.png`) into `known_faces/` and restart. Filenames may use an underscore to allow multiple photos per person: `john_1.jpg`, `john_2.jpg`, both resolve to the name `john`.
* **In-app** — type a name in Settings → "Add Authorized Person" and click **Capture & Add**. The current camera frame is saved to `known_faces/<name>.jpg` and the recognizer hot-reloads.

---

## 2. What FESS is

FESS is a desktop application that turns a webcam into an intelligent surveillance camera:

* **Detection** — `ultralytics` YOLOv8-pose runs on every frame, locating people and their joints (face / wrists).
* **ROI breach** — a configurable polygon ("restricted area") drawn over the live feed. If a tracked keypoint (nose, left wrist, right wrist) enters that polygon, the frame is flagged as **CRITICAL**.
* **Identity check** — when `dlib` + `face_recognition` are installed, faces are compared against the `known_faces/` folder. The codebase wires identity all the way through, but the legacy detector forces `name = "Unknown"` in the detection loop (intentional — we preserved exact v1 behaviour).
* **Reaction on CRITICAL (armed)**:
  1. Play a WAV siren via `winsound` (Windows).
  2. Start an AVI video recording.
  3. Save a JPEG snapshot to `logs/`.
  4. Send the snapshot to a Telegram chat (subject to cooldown — default 30 s).
  5. Append a structured event to `logs/events.jsonl`.
* **GUI** — CustomTkinter dashboard with live feed, status badges, stat cards, activity log, evidence gallery, settings tab. Auto-armed at startup.

The v2 refactor preserves every user-visible behaviour of v1 but layers the code so it is testable and extensible.

---

## 3. Architecture in one picture

```
┌────────────────────────────────────────────────────────────┐
│ presentation/  ─ CustomTkinter GUI                         │  ← user interacts here
│   ├─ app.py             (window + main update loop)        │
│   ├─ views/             (Dashboard / Gallery / Settings)   │
│   ├─ widgets/           (VideoPanel, StatusBadge, ...)     │
│   └─ view_models.py     (Tk-thread event marshalling)      │
└─────────────────────────────┬──────────────────────────────┘
                              │ calls ports + listens to EventBus
                              ▼
┌────────────────────────────────────────────────────────────┐
│ application/   ─ use-cases, framework-free                 │
│   ├─ ports.py           (Protocol interfaces)              │
│   ├─ surveillance_      (the main per-frame use-case)      │
│   │     service.py                                         │
│   ├─ alert_dispatcher   (cooldown + dedup)                 │
│   │     .py                                                │
│   └─ events.py          (in-process pub/sub bus)           │
└─────────────────────────────┬──────────────────────────────┘
                              │ depends on
                              ▼
┌────────────────────────────────────────────────────────────┐
│ domain/        ─ pure Python, zero project imports         │
│   ├─ entities.py        (Detection, AlertEvent, ...)       │
│   ├─ enums.py           (ThreatLevel, SystemMode)          │
│   ├─ value_objects.py   (ROI, BoundingBox, Confidence)     │
│   └─ state_machine.py   (transition rules)                 │
└────────────────────────────────────────────────────────────┘
                              ▲
                              │ implemented by
┌────────────────────────────────────────────────────────────┐
│ infrastructure/ ─ concrete adapters (cv2, ultralytics, …)  │
│   ├─ camera/            (OpenCV camera, fake camera)       │
│   ├─ detection/         (YOLOv8 adapter + model loader)    │
│   ├─ face/              (dlib recognizer + null fallback)  │
│   ├─ notification/      (Telegram bot on async thread)     │
│   ├─ recording/         (cv2.VideoWriter)                  │
│   ├─ alarm/             (winsound siren)                   │
│   ├─ rendering/         (frame overlay drawing)            │
│   └─ persistence/       (snapshot store, jsonl event log)  │
└────────────────────────────────────────────────────────────┘

         ┌────────────────────────────────────────────┐
         │ container.py — composition root            │
         │   the only file allowed to import every    │
         │   layer; builds the graph and hands it     │
         │   to the GUI.                              │
         └────────────────────────────────────────────┘
```

**Dependency rule**: imports flow **inward only**. `domain` imports nothing. `application` imports only `domain`. `infrastructure` imports `application` + `domain` to know which Protocols to implement, but no other adapter. `presentation` imports `application` + `domain`, never raw `cv2`/`ultralytics`/`telegram`/`face_recognition`.

`container.py` is the single exception — it deliberately imports from every layer to wire the object graph.

---

## 4. Complete directory tree

```
Falcon-Eye-Security-System-main/
├── main.py                             # thin entry point (~25 lines)
├── run.bat                             # one-click installer + launcher
├── pyproject.toml                      # project metadata + tool config
├── requirements.txt                    # pinned dep list (compat)
├── .env.example                        # env template
├── README.md                           # quick overview
├── MIGRATION.md                        # v1 → v2 file movement map
├── DOCUMENTATION.md                    # ← this file
├── siren.wav                           # alarm sound
├── yolov8n-pose.pt                     # YOLOv8 pose weights (auto-downloaded if absent)
├── known_faces/                        # authorized face images
├── logs/                               # snapshots + AVI clips + events.jsonl + fess.log
├── models/                             # (reserved) extra YOLO weights
├── src/fess/
│   ├── __init__.py                     # package version
│   ├── __main__.py                     # enables `python -m fess`
│   ├── container.py                    # composition root
│   ├── logging_setup.py                # stdlib logging config
│   │
│   ├── domain/                         # PURE — no project imports
│   │   ├── entities.py                 # Detection, Person, AlertEvent, SystemState
│   │   ├── enums.py                    # ThreatLevel, SystemMode, PersonStatus
│   │   ├── value_objects.py            # ROI, BoundingBox, Confidence, FaceEncoding
│   │   └── state_machine.py            # evaluate_frame_threat(), next_state()
│   │
│   ├── application/
│   │   ├── ports.py                    # Protocols: Camera, Detector, Notifier, …
│   │   ├── surveillance_service.py     # per-frame use-case
│   │   ├── alert_dispatcher.py         # cooldown + dedup
│   │   └── events.py                   # in-process EventBus
│   │
│   ├── infrastructure/
│   │   ├── clock.py                    # SystemClock (wraps time.time)
│   │   ├── camera/
│   │   │   ├── opencv_camera.py        # ThreadedOpenCVCamera
│   │   │   └── fake_camera.py          # test fixture
│   │   ├── detection/
│   │   │   ├── yolov8_detector.py      # YOLOv8 pose adapter
│   │   │   └── model_loader.py         # resolves weights path
│   │   ├── face/
│   │   │   ├── dlib_recognizer.py      # dlib + face_recognition
│   │   │   ├── known_faces_repo.py     # disk I/O for known_faces/
│   │   │   └── null_recognizer.py      # fallback when dlib missing
│   │   ├── notification/
│   │   │   └── telegram_notifier.py    # async telegram on a dedicated thread
│   │   ├── recording/
│   │   │   └── opencv_recorder.py      # cv2.VideoWriter (XVID/AVI)
│   │   ├── alarm/
│   │   │   └── winsound_alarm.py       # WAV siren (Windows stdlib)
│   │   ├── rendering/
│   │   │   └── overlay.py              # draws ARMED / REC / timestamp on frame
│   │   └── persistence/
│   │       ├── snapshot_store.py       # JPEG to logs/
│   │       └── event_log.py            # JSONL alert log
│   │
│   ├── presentation/
│   │   ├── app.py                      # CTk window + update loop + PIN dialog
│   │   ├── colors.py                   # palette
│   │   ├── view_models.py              # TkEventBridge (marshal bus → Tk thread)
│   │   ├── views/
│   │   │   ├── dashboard_view.py
│   │   │   ├── gallery_view.py
│   │   │   └── settings_view.py
│   │   └── widgets/
│   │       ├── video_panel.py
│   │       ├── status_badge.py         # also defines StatCard
│   │       └── control_bar.py
│   │
│   └── config/
│       └── settings.py                 # Settings dataclass + load_settings()
│
└── tests/
    ├── conftest.py                     # makes src/ importable
    ├── unit/
    │   ├── test_state_machine.py       # 9 tests
    │   ├── test_alert_dispatcher.py    # 6 tests
    │   └── test_surveillance_service.py # 5 tests
    └── integration/
        └── test_yolov8_detector.py     # auto-skip if no weights
```

---

## 5. Domain layer

> Rule: a file in `domain/` may import from `dataclasses`, `enum`, `datetime`, `typing` and similar stdlib. It may **not** import `numpy`, `cv2`, anything from `application/`, `infrastructure/`, or `presentation/`.

### `domain/enums.py`

Three enum classes:

| Class | Values | Meaning |
|---|---|---|
| `ThreatLevel` | `SAFE` / `WARNING` / `CRITICAL` | Per-frame severity. `WARNING` = person present but outside the ROI. `CRITICAL` = at least one breach. |
| `SystemMode` | `ARMED` / `DISARMED` | When `DISARMED`, alerts/siren/recording are paused (the camera and detector keep running so the GUI still shows the feed). |
| `PersonStatus` | `AUTHORIZED` / `UNKNOWN` / `CRITICAL` / `SAFE` | Per-detection label used by the detector overlay (drives box colour). |

Each enum inherits `str, Enum` so values are JSON-serialisable directly.

### `domain/value_objects.py`

Frozen dataclasses with light validation:

* **`Confidence`** — `float` in `[0, 1]`. Raises `ValueError` if out of range. `__float__` makes it pluggable into NumPy math.
* **`BoundingBox`** — pixel-space `(x1, y1, x2, y2)` with `.width`, `.height`, `.as_tuple()`.
* **`ROI`** — polygon points stored as **normalized** `(x, y)` in `[0, 1]`. Requires ≥ 3 points; raises on out-of-range coords. The adapter scales these to pixel coordinates each frame, so the ROI is resolution-independent. Build with `ROI.from_sequence([(0.5, 0.2), ...])`.
* **`FaceEncoding`** — `(name, vector)` pair. The vector is a tuple of floats (not a numpy array) so the type stays framework-agnostic. Currently used by the recognizer adapter internally; the legacy detector loop does not consume it (see "Why face recognition is wired but disabled" below).

### `domain/entities.py`

* **`Person`** — `(name: str, is_authorized: bool)`. Default `"Unknown"` / `False`.
* **`Detection`** — one person detected in a frame. Carries:
  * `bbox` (BoundingBox)
  * `confidence` (Confidence)
  * `track_id` (-1 if tracker did not assign one)
  * `person` (Person)
  * `status` (PersonStatus)
  * `is_breach` (`True` when any of the watched keypoints is inside the ROI)
  * `breach_points` — tuple of pixel coords that breached, used by overlays
* **`AlertEvent`** — what gets sent to Telegram and persisted to `events.jsonl`. Fields: `timestamp`, `threat_level`, `message`, `snapshot_path`.
* **`SystemState`** — single snapshot of "what to display": mode, threat level, counters, recording flag, online flag, recognizer availability. The dashboard view subscribes to this and renders it whole.

All entities are `frozen=True` — mutations produce a new copy via `dataclasses.replace`. This keeps state transitions auditable.

### `domain/state_machine.py`

Three pure functions:

```python
evaluate_frame_threat(detections) -> ThreatLevel
    # SAFE if no detections, WARNING if any person, CRITICAL on any breach.

next_state(current, incoming) -> ThreatLevel
    # Currently `lambda c, i: i` — frames are evaluated independently.
    # Surfaced as a function so hysteresis or smoothing can be added in
    # one place, tested in isolation.

status_for_detection(is_breach, is_authorized) -> PersonStatus
    # AUTHORIZED beats everything else; otherwise breach → CRITICAL,
    # else SAFE. Drives the green/red box colour.
```

Why this is its own module: every transition is unit-tested by `tests/unit/test_state_machine.py` without needing OpenCV, YOLO, or a webcam.

---

## 6. Application layer

> Rule: an `application/` file imports only from `domain/`, stdlib, and (necessarily) `numpy` because frames cross the boundary as numpy arrays. It must **not** import from `infrastructure/` or `presentation/`.

### `application/ports.py`

Defines the **seam** between use-cases and the outside world. Every adapter the system needs is described here as a `typing.Protocol`:

| Port | Methods | Concrete adapter(s) |
|---|---|---|
| `CameraPort` | `read() -> Optional[ndarray]`, `release()` | `ThreadedOpenCVCamera`, `FakeCamera` |
| `DetectorPort` | `detect(frame, roi) -> (annotated, [Detection])` | `YOLOv8Detector` |
| `FaceRecognizerPort` | `is_available`, `identify(frame, bbox)`, `refresh()`, `save_known_face(frame, name)` | `DlibFaceRecognizer`, `NullFaceRecognizer` |
| `NotifierPort` | `start()`, `stop()`, `send_alert(image_path, message)`, `is_online`, `is_armed` | `TelegramNotifier` |
| `AlarmPort` | `play()`, `stop()` | `WinsoundAlarm` |
| `RecorderPort` | `is_recording`, `start(frame)`, `write(frame)`, `stop()` | `OpenCVRecorder` |
| `SnapshotStorePort` | `save(frame, label) -> path` | `SnapshotStore` |
| `EventLogPort` | `append(event)` | `JSONLEventLog` |
| `ClockPort` | `now() -> float` | `SystemClock` (or a test fake) |
| `EventBusPort` | `publish(topic, payload)`, `subscribe(topic, handler)` | `EventBus` |

Why `Protocol` and not abstract base classes:

1. Concrete adapters do not need to inherit — they just match the shape.
2. Test fakes are trivially type-compatible without subclassing.
3. Keeps the dependency direction strict: infrastructure depends on application (for the Protocol shapes); application never reaches the other direction.

`@runtime_checkable` is set on each Protocol so `isinstance(obj, NotifierPort)` works for diagnostic checks.

### `application/events.py`

A tiny thread-safe pub/sub bus:

```python
TOPIC_FRAME      # (annotated ndarray, ThreatLevel)
TOPIC_DETECTIONS # list[Detection]
TOPIC_ALERT      # AlertEvent
TOPIC_STATE      # SystemState
TOPIC_LOG        # (message: str, level: str)
TOPIC_ERROR      # str
```

* `publish` invokes every handler synchronously on the publisher's thread.
* A handler that raises is swallowed (a buggy subscriber must not kill the publisher).
* `subscribe` is locked for thread safety.

The GUI never subscribes directly — it goes through `presentation/view_models.py::TkEventBridge`, which wraps each handler in a `root.after(0, ...)` so widget mutations land on the Tk main thread.

### `application/alert_dispatcher.py`

Owns the cooldown timer:

```python
class AlertDispatcher:
    def __init__(self, notifier, snapshot_store, event_log, clock, cooldown_seconds): ...
    def set_cooldown(self, seconds): ...
    def dispatch(self, threat_level, frame) -> DispatchDecision: ...
```

`dispatch` is the single decision point for "do we send an alert right now?". Returns a `DispatchDecision(sent, reason, event)` so callers can update statistics / log lines without re-implementing the rules.

Flow:

1. If `threat_level` ≠ `CRITICAL` → `DispatchDecision(False, "not_critical")`.
2. If notifier is disarmed → `(False, "disarmed")`.
3. If `now() - last_alert_time ≤ cooldown_seconds` → `(False, "cooldown")`.
4. Persist snapshot via `snapshot_store.save(frame)`. On failure → `(False, "snapshot_failed")`.
5. Build the `AlertEvent`, send via `notifier.send_alert(path, message)` (failure is logged but the dispatcher still records success — the snapshot is on disk and we don't want to retry-storm Telegram).
6. Append to event log (failure is logged, non-fatal).
7. Update `last_alert_time = now()`.
8. Return `(True, "ok", event)`.

**Bug we caught & fixed during the refactor**: the v1 code accidentally relied on `time.time()` returning a huge Unix epoch number to make `time_since_last > cooldown` evaluate to True on the first frame (because `last_alert_time` starts at 0). With a `FakeClock` starting at 0, the first alert would have been blocked. Fix: initialise `_last_alert_time` to `float("-inf")`. Same behaviour in production, deterministic in tests.

### `application/surveillance_service.py`

The core use-case. One call to `process_once()` = one frame of work.

```python
class SurveillanceService:
    def __init__(self, camera, detector, notifier, alarm, recorder,
                 alert_dispatcher, event_bus, roi, clock,
                 overlay_renderer=None):
        ...

    def process_once(self) -> Optional[ndarray]:
        # 1. camera.read() — handle None / errors
        # 2. detector.detect(frame, roi) — handle errors
        # 3. evaluate_frame_threat(detections)
        # 4. compute statistics, mutate SystemState, publish on bus
        # 5. if CRITICAL and ARMED:
        #       alarm.play(); recorder.start(frame); dispatcher.dispatch(...)
        # 6. if not CRITICAL and recorder running >= 5s:
        #       recorder.stop()
        # 7. if recorder running and elapsed > 10s:
        #       recorder.stop()
        # 8. else recorder.write(frame)
        # 9. overlay_renderer(frame, armed=..., is_recording=...)
        # 10. event_bus.publish(TOPIC_FRAME, (annotated, new_level))
        # 11. return annotated frame for the caller to render
```

Public methods used by the GUI:

* `arm()` / `disarm()` — toggle mode + propagate to notifier.
* `set_sound_enabled(bool)` — settings tab switch.
* `set_cooldown(seconds)` — settings tab slider.
* `set_confidence_threshold(value)` — forwards to detector if it supports it.
* `state` (property) — current `SystemState` (thread-safe read).

Every external call is wrapped in `_safe(callable, message)`. Errors are logged with full traceback; the loop keeps running. The intent is "never crash the app — surface every failure to the activity log instead."

---

## 7. Infrastructure layer

> Rule: infrastructure adapters implement the application Protocols. They may import third-party libraries freely. They depend on `application/ports` (for the shapes they implement) and `domain/` (for the types they construct). They never import from each other (with one exception — `dlib_recognizer` uses `known_faces_repo` as a private helper).

### `infrastructure/clock.py`

```python
class SystemClock:
    def now(self) -> float:
        return time.time()
```

Three lines. Exists so unit tests can substitute a `FakeClock` that's advanced manually.

### `infrastructure/camera/opencv_camera.py`

`ThreadedOpenCVCamera` — port of v1's `ThreadedCamera`. A daemon thread continuously reads from `cv2.VideoCapture(src)`. Frames are stashed into a `queue.Queue(maxsize=2)`; when the queue is full the oldest is discarded so consumers always see the freshest frame.

| Method | Behaviour |
|---|---|
| `read()` | Non-blocking — returns the latest frame or `None`. |
| `release()` | Sets the running flag false and releases the cv2 capture. |

Configurable: `src` (int / str / RTSP URL), `width`, `height`. All controlled by `.env`.

### `infrastructure/camera/fake_camera.py`

A drop-in `CameraPort` for tests. Holds a `deque` of preloaded frames. `read()` pops the next one; `push()` adds. Used in `tests/unit/test_surveillance_service.py`.

### `infrastructure/detection/yolov8_detector.py`

The biggest adapter. A surgical port of v1's `ObjectDetector`.

* Lazy-imports `from ultralytics import YOLO` so unit tests don't pay the import cost.
* Loads the weights from `model_path`. On failure, logs + re-raises (the container is expected to surface a fatal error to the user).
* `detect(frame, roi)`:
  1. Calls `self.model.track(frame, classes=[0], conf=threshold, persist=True, verbose=False)`. `persist=True` enables consistent tracker IDs across frames.
  2. Builds a pixel-space polygon from the normalized `roi.points` and `cv2.polylines`'s it onto the frame with the "Restricted Area" label.
  3. For each detection:
     * Pulls `xyxy`, track ID, confidence.
     * Pulls the 17-keypoint pose array. Checks the **nose (0)**, **left wrist (9)** and **right wrist (10)**.
     * Each keypoint with `conf > 0.5` is tested against the ROI polygon via `cv2.pointPolygonTest`. If any is inside, `is_breach = True`.
     * Forces `name = "Unknown"` and `is_authorized = False` — preserves v1 behaviour. The face_recognizer is held as a collaborator and available for future logic; the current detector intentionally does not call it.
     * Derives a face bounding box from face keypoints (0..4), enforces a square shape, adds 80 % padding, clips to image bounds.
     * Draws the box and label (`"INTRUDER [BREACH]"` when breached, otherwise the name).
  4. Returns the annotated frame and the list of `Detection` dataclasses.

`set_confidence_threshold(value)` lets the settings slider live-tweak the YOLO confidence cut-off.

### `infrastructure/detection/model_loader.py`

Resolves the weights path. Search order:

1. `<project_root>/yolov8n-pose.pt` (legacy location, shipped in the repo)
2. `<models_dir>/yolov8n-pose.pt`
3. Return the bare name → `ultralytics` downloads it on first instantiation.

### `infrastructure/face/known_faces_repo.py`

Owns the disk-I/O half of face recognition:

* `load_all()` — iterates `known_faces/`, reads each `.jpg`/`.jpeg`/`.png`, BGR→RGB conversion, `face_recognition.face_encodings()`, returns `(encodings, names)` lists.
* File-naming convention: split on `_` to allow multiple photos per person. `john_1.jpg` and `john_2.jpg` both resolve to `john`.
* All failures are logged at WARNING level — a single corrupt image cannot break the rest.

### `infrastructure/face/dlib_recognizer.py`

Concrete `FaceRecognizerPort`. Tries `import face_recognition`; on `ImportError` sets `is_available = False`, logs the error, and the container hot-swaps to `NullFaceRecognizer`.

* `identify(frame, bbox)` — crops the face from the frame, encodes, calls `compare_faces(encodings, encoding, tolerance=0.5)`. Returns the first matched name or `"Unknown"`.
* `refresh()` — re-runs `KnownFacesRepo.load_all()`. Used after the user adds a face via Settings.
* `save_known_face(frame, name)` — writes `<name>.jpg` to `known_faces/`, then calls `refresh()`. Replaces the v1 `cv2.imwrite` call that used to live in the GUI.

### `infrastructure/face/null_recognizer.py`

The fallback. Always reports `is_available = False` and `identify(...) = "Unknown"`. **Still saves** files in `save_known_face` so that a user who installs `dlib` later finds their captured photos already in place.

### `infrastructure/notification/telegram_notifier.py`

Implements `NotifierPort`. Owns:

* a daemon thread (`self.thread`)
* an asyncio event loop running forever on that thread (`self.loop`)
* a `telegram.ext.Application` polling for `/start`, `/arm`, `/disarm` commands

Key methods:

| Method | Thread | Notes |
|---|---|---|
| `start()` | caller's | Spawns the daemon thread. No-op if token missing. |
| `stop()` | caller's | Best-effort — daemon thread dies with the process. |
| `send_alert(image_path, message)` | caller's | Schedules the coroutine on `self.loop` via `asyncio.run_coroutine_threadsafe`. Returns immediately. |
| `_init_bot` | bot thread's | Builds `Application`, registers handlers, starts polling. |
| `_send_alert_coroutine` | bot thread's | Opens the image, calls `bot.send_photo(...)`. |

Authorization: `ALLOWED_TELEGRAM_IDS` is checked before every command. Empty list = allow anyone (logged as a warning at startup).

### `infrastructure/recording/opencv_recorder.py`

Implements `RecorderPort` via `cv2.VideoWriter` (XVID, 20 fps default). Files land in `logs/alert_<timestamp>.avi`. `is_recording` is a simple "writer is non-None" check. `started_at` exposes the `time.time()` of the last `start()` so the service can enforce 5–10 second clip lengths.

### `infrastructure/alarm/winsound_alarm.py`

Single-file siren. On Windows: `winsound.PlaySound(siren_path, SND_FILENAME | SND_ASYNC)`. On other OSes: `import winsound` fails, `_AVAILABLE = False`, and every method is a no-op (so tests pass on Linux/macOS).

### `infrastructure/rendering/overlay.py`

Stamps the live status banner onto a frame in place:

* Semi-transparent dark bar across the top 60 px (`cv2.addWeighted` blend).
* `"● ARMED"` or `"○ STANDBY"` text on the left, green or grey.
* A red circle + `"REC"` text when `is_recording`.
* `YYYY-MM-DD HH:MM:SS` timestamp on the right.

Lives in **infrastructure** because cv2 is involved. The surveillance service receives this as an injected `Callable` (`overlay_renderer`) and applies it after detection / recording have run. This keeps the presentation layer cv2-free.

### `infrastructure/persistence/snapshot_store.py`

`save(frame, label="alert") -> path`. Writes `<label>_<YYYYmmdd_HHMMSS>.jpg` to `logs/`. Raises `IOError` if `cv2.imwrite` returns False (disk full, permission, etc.) so the dispatcher can short-circuit and return `("snapshot_failed", False)`.

### `infrastructure/persistence/event_log.py`

`JSONLEventLog.append(event)` — one JSON object per line in `logs/events.jsonl`. Locked for thread safety. Handles datetime serialisation (ISO 8601). Never raises — failures are logged.

---

## 8. Presentation layer

> Rule: imports from `application/` (services + ports + events), `domain/` (enums + entities), and the local view-model bridge. **No cv2, ultralytics, face_recognition, telegram.** Use `PIL` + `numpy` + `customtkinter` for visuals.

### `presentation/colors.py`

A single `Colors` class holding the palette. Anyone who wants `Colors.SUCCESS` imports this.

### `presentation/widgets/status_badge.py`

* `StatusBadge` — icon + label + colour-coded status text. Used for "System Mode: ARMED" and "Telegram Bot: ONLINE/OFFLINE".
* `StatCard` — compact tile for a numeric counter (Total Detections, Authorized, Intruders, Alerts Sent).

### `presentation/widgets/video_panel.py`

Renders a frame inside a `CTkLabel`:

* BGR → RGB via numpy slicing (`frame[:, :, ::-1]`) — no cv2 dependency.
* Aspect-ratio preserving resize using Pillow's LANCZOS resampling.
* Holds a reference to the `CTkImage` on the label to defeat tkinter's GC quirk.

### `presentation/widgets/control_bar.py`

Three buttons: ARM, DISARM, EXIT. Callbacks are passed in by the parent so the widget knows nothing about the service.

### `presentation/view_models.py::TkEventBridge`

```python
bridge = TkEventBridge(root, container.event_bus)
bridge.on(TOPIC_STATE, lambda state: dashboard.apply_state(state))
```

Each subscription wraps the handler in `root.after(0, lambda: handler(payload))` so widget mutations from background threads (notably the surveillance loop and the Telegram thread) happen on the Tk thread.

### `presentation/views/dashboard_view.py`

Builds the Controls tab. Sections: System Status (2 badges), Statistics (4 stat cards), Controls (3 buttons), Activity Log (CTkTextbox).

Key methods:

* `apply_state(SystemState)` — re-renders all badges + stat cards from one immutable state object. Idempotent.
* `add_log(message, level)` — appends a colour-coded line with timestamp + icon. Locks/unlocks the textbox around the insert.

### `presentation/views/gallery_view.py`

Builds the Gallery tab. Reads `logs/*.jpg`, sorts descending, takes the top 20. Renders each as a card with a thumbnail (`PIL.Image.thumbnail((250, 200))`) and the filename. A "🔄 Refresh Gallery" button at the bottom calls `refresh()` manually; the dashboard also triggers `refresh()` automatically every time `alerts_sent` increments.

### `presentation/views/settings_view.py`

Builds the Settings tab. Wires:

* Siren switch → `surveillance.set_sound_enabled`
* Confidence slider → `surveillance.set_confidence_threshold`
* Cooldown slider → `surveillance.set_cooldown`
* Capture-name field + button → `camera.read()` → `face_recognizer.save_known_face(frame, name)` → log success.

This is the only view that holds direct references to ports (`CameraPort`, `FaceRecognizerPort`) — every other action goes through the surveillance service.

### `presentation/app.py`

Top-level CTk window + entry function.

* `class FESSApp(ctk.CTk)`:
  * `__init__(container)` — accepts the wired-up container, builds the UI, subscribes to bus topics via `TkEventBridge`.
  * `_build_ui()` — header bar (logo + clock), left = `VideoPanel`, right = a `CTkTabview` with Dashboard / Gallery / Settings.
  * `update_frame()` — Tk-scheduled loop. Calls `surveillance.process_once()`, then `video_panel.render(frame)`. Re-arms itself with `self.after(10, self.update_frame)`. **The single Tk-thread heartbeat.**
  * `_arm` / `_disarm` — invoke `surveillance.arm()` / `disarm()` and append an activity-log line.
  * `on_closing` — sets `running=False`, calls `container.shutdown()`, destroys the window.
  * `_on_state`, `_on_log`, `_on_error` — event-bus handlers.
* `class PinDialog(ctk.CTkToplevel)` — modal PIN entry. The PIN is read from `Settings.gui_pin` (env `FESS_PIN`, default `1234`).
* `run_app(container)` — builds the window, hides it, shows the PIN dialog after 300 ms, then on success deiconifies and calls `start_system()` (which kicks off `update_frame()`).

---

## 9. Config, logging, container

### `config/settings.py`

A **frozen** dataclass holding every configurable value. Built via `load_settings()`:

1. If `python-dotenv` is installed, `.env` is loaded into the process environment.
2. Each env var is read with a typed default.
3. Directories (`logs/`, `models/`, `known_faces/`) are created if missing.

Why a dataclass and not `pydantic-settings`: `pydantic` is heavy and not strictly necessary. The optional dep is declared in `pyproject.toml [project.optional-dependencies]` so anyone who wants validation by pydantic can opt in.

Helper properties:

* `telegram_enabled` — true unless the token is empty or the literal `"your_token_here"`.
* `chat_id_valid` — analogous check.

### `logging_setup.py`

```python
configure_logging(logs_dir, level="INFO", filename="fess.log")
```

* Installs two handlers on the root logger:
  * `StreamHandler` (stderr) at the requested level.
  * `RotatingFileHandler` (`logs/fess.log`, 10 MB × 5 backups) at DEBUG.
* Format: `2026-05-18 15:23:42 [INFO] fess.application.surveillance_service — message`.
* Silences noisy loggers: `httpx`, `telegram`, `asyncio`, `PIL` are clamped to WARNING.
* Idempotent — second call is a no-op.

### `container.py`

The **composition root** — the only file allowed to import from every layer. Two responsibilities:

1. **Build** the object graph from `Settings`. Order matters: face recognizer → detector → camera → notifier → alarm/recorder/persistence → dispatcher → service.
2. **Tear it down** cleanly on shutdown — `release()` the camera, `stop()` the recorder, `stop()` the notifier. Each call is wrapped in try/except so one failure doesn't skip the others.

Two notable wiring decisions:

* If `DlibFaceRecognizer.is_available` is False after construction, the container swaps it for a `NullFaceRecognizer` so downstream code never has to check. The replacement still implements `save_known_face` (the user can capture photos in null mode and they'll be picked up after installing dlib).
* The container injects `infrastructure.rendering.overlay.draw_status_overlay` as the `overlay_renderer` of the surveillance service. This keeps cv2 out of the presentation layer.

---

## 10. The runtime in motion

```
T=0      python main.py
T=0      main.py adds src/ to sys.path, imports fess.container, calls build_container()
T=0      Settings loaded from .env (or defaults), logs/ etc. ensured.
T=0      DlibFaceRecognizer ctor: tries to import face_recognition.
         - success → load known_faces/, build encodings.
         - fail    → log error, swap in NullFaceRecognizer.
T=0      YOLOv8Detector ctor: ultralytics.YOLO(model_path).
T=0      ThreadedOpenCVCamera ctor: cv2.VideoCapture; reader thread starts.
T=0      TelegramNotifier.start(): spawns daemon thread that opens an asyncio loop
         and starts polling Telegram.
T=0      AlertDispatcher built. SurveillanceService built. Container returned.

T=0      run_app(container) builds FESSApp, withdraws the window, schedules
         show_pin_dialog 300 ms out.

T=0.3s   PIN dialog appears.
T=?      User types 1234 + Enter.
T=?+200ms FESSApp.start_system() → first call to update_frame().

every 10ms (Tk after(10)):
  ┌─────────────────────────────────────────────────────────────────────┐
  │ time_label updates                                                  │
  │ frame = surveillance.process_once()                                 │
  │   ├─ camera.read()                                                  │
  │   ├─ detector.detect(frame, roi)         ← YOLOv8 pose inference   │
  │   ├─ evaluate_frame_threat(detections)                              │
  │   ├─ update SystemState, publish on bus                             │
  │   ├─ if CRITICAL + ARMED:                                           │
  │   │     alarm.play()                                                │
  │   │     recorder.start(frame) (if not already)                      │
  │   │     dispatcher.dispatch(...)                                    │
  │   │       ├─ cooldown check                                         │
  │   │       ├─ snapshot_store.save(frame)                             │
  │   │       ├─ notifier.send_alert(path, msg)  (async, non-blocking)  │
  │   │       └─ event_log.append(event)                                │
  │   ├─ if not CRITICAL + recorder running > 5s → recorder.stop()      │
  │   ├─ if recorder running:                                           │
  │   │     recorder.write(frame)                                       │
  │   │     if elapsed > 10s → recorder.stop()                          │
  │   └─ overlay_renderer(frame, armed=..., is_recording=...)           │
  │ video_panel.render(frame)                                           │
  │ self.after(10, update_frame)                                        │
  └─────────────────────────────────────────────────────────────────────┘

User clicks EXIT or closes window:
  on_closing() → running=False → container.shutdown() → destroy()
```

The `after(10, ...)` does **not** guarantee a 100 fps loop — Tk schedules the next call 10 ms *after* the current call returns. So effective fps = `1 / (10ms + inference time)`. On a typical laptop CPU running YOLOv8n-pose, that's 15–30 fps.

---

## 11. Threading model

Four threads live at runtime:

| Thread | Role | Created by |
|---|---|---|
| Main (Tk) | GUI + per-frame loop. **The only thread allowed to touch tkinter widgets.** | `python main.py` |
| Camera reader | Daemon. Loops on `cv2.VideoCapture.read()` and pushes into a 2-slot queue. | `ThreadedOpenCVCamera.__init__` |
| Telegram | Daemon. Runs an asyncio event loop forever; handles polling + outgoing `send_photo`. | `TelegramNotifier.start()` |
| Recorder writer | None — `cv2.VideoWriter.write()` is called inline on the Tk thread from `surveillance.process_once()`. | n/a |

**Cross-thread communication**:

* Camera → Tk: `queue.Queue` of length 2, drained by `read()` on the Tk thread.
* Surveillance → GUI: the `EventBus`. Publishes happen on the Tk thread (since `process_once()` runs there), so `TkEventBridge` is technically a marshalling pass-through. The design accommodates background-thread publishers (Telegram command handlers can fire `is_armed_changed` callbacks that mutate state from the asyncio thread).
* Tk → Telegram: `asyncio.run_coroutine_threadsafe(coro, loop)` — fire-and-forget.

No `time.sleep` runs on the Tk thread. The closest thing is the 10-ms `after()` scheduler.

---

## 12. Configuration reference

All env vars are optional. Defaults are inside `Settings`.

| Variable | Default | Description |
|---|---|---|
| `TELEGRAM_TOKEN` | `""` | Bot token from @BotFather. Empty or `"your_token_here"` disables Telegram entirely; the app still runs. |
| `CHAT_ID` | `""` | Telegram chat ID for outgoing alerts. |
| `ALLOWED_TELEGRAM_IDS` | `""` | Comma-separated user IDs allowed to run `/arm` and `/disarm`. Empty = anyone. |
| `CAMERA_INDEX` | `0` | Webcam index (int) or RTSP URL / file path (str). |
| `CAMERA_WIDTH` | `1280` | Requested resolution width. The camera may downgrade if unsupported. |
| `CAMERA_HEIGHT` | `720` | Requested resolution height. |
| `MODEL_PATH` | `yolov8n-pose.pt` | Weights filename — resolved against project root, then `models/`, then downloaded. |
| `CONFIDENCE_THRESHOLD` | `0.6` | YOLO confidence cut-off; live-tweakable via the GUI slider. |
| `ALERT_COOLDOWN` | `30` | Seconds between consecutive Telegram alerts. Live-tweakable. |
| `SIREN_FILE` | `siren.wav` | Path (relative to project root) of the alarm WAV. |
| `FESS_PIN` | `1234` | PIN required at startup. |
| `LOG_LEVEL` | `INFO` | `DEBUG` / `INFO` / `WARNING` / `ERROR`. |

`.env.example` ships all of these with explanatory comments. Copy it to `.env` and edit.

### ROI (Region of Interest)

The ROI polygon is not in `.env`. It lives in `Settings.roi_points` and defaults to a right-half rectangle:

```python
roi_points = (
    (0.50, 0.20),  # top-left
    (0.90, 0.20),  # top-right
    (0.90, 0.85),  # bottom-right
    (0.50, 0.85),  # bottom-left
)
```

Values are normalized `[0, 1]`, so the polygon scales with resolution. To customise the ROI, edit `src/fess/config/settings.py` and change the default tuple. (A future extension could expose this as a JSON env var.)

---

## 13. Tests

### Unit tests (run in CI)

```bash
pytest tests/unit -v
```

20 tests across 3 files. All use fakes — no webcam, no GPU, no internet, no disk writes. Completes in ~0.25 s on a laptop.

* **`test_state_machine.py`** — 9 tests covering every threat-level transition and the 4 `status_for_detection` branches.
* **`test_alert_dispatcher.py`** — 6 tests: first dispatch, non-critical, disarmed, cooldown window, cooldown expiration, `set_cooldown` mid-flight. All use a `FakeClock` (no real time elapses).
* **`test_surveillance_service.py`** — 5 tests using full fakes (`FakeCamera`, `FakeDetector`, `FakeNotifier`, `FakeAlarm`, `FakeRecorder`, `FakeSnapshotStore`, `FakeEventLog`). Verifies the headline guarantee: **"unknown person in ROI triggers exactly one Telegram alert per cooldown window"**.

### Integration test

```bash
pytest tests/integration -m integration
```

* **`test_yolov8_detector.py`** — loads the real YOLOv8 weights from `yolov8n-pose.pt` and runs inference on a blank frame. Auto-skips when:
  * `numpy`, `ultralytics` or the weights are missing
  * Pytest is run without the `integration` marker.

This keeps CI fast while still allowing a real-stack smoke test locally.

### Fakes (live under `tests/unit/` and `src/fess/infrastructure/camera/fake_camera.py`)

| Fake | What it stubs | How to drive |
|---|---|---|
| `FakeCamera` | `CameraPort` | Pre-load a list of frames; `read()` pops them in order. |
| `FakeDetector` | `DetectorPort` | Pre-load lists of `Detection`; one list per `detect()` call. |
| `FakeNotifier` | `NotifierPort` | Records `(path, message)` tuples in `.calls`. |
| `FakeAlarm` | `AlarmPort` | Counts `.played`. |
| `FakeRecorder` | `RecorderPort` | Tracks `.start_calls`, `.stop_calls`, `.frames_written`. |
| `FakeSnapshotStore` | `SnapshotStorePort` | Returns a synthetic path; tracks `.paths`. |
| `FakeEventLog` | `EventLogPort` | Stores events in `.events`. |
| `FakeClock` | `ClockPort` | `advance(seconds)` to fast-forward. |

---

## 14. How to extend the system

Because every adapter is hidden behind a Protocol, swapping any one part is a single-file change.

### Replace YOLOv8 with a different detector

1. Create `src/fess/infrastructure/detection/onnx_detector.py`.
2. Define a class with `detect(frame, roi) -> (annotated, [Detection])`.
3. In `container.py`, replace:
   ```python
   detector = YOLOv8Detector(...)
   ```
   with:
   ```python
   detector = ONNXDetector(...)
   ```

Nothing else changes. The service, GUI, and tests are unaffected.

### Use an RTSP camera instead of a webcam

1. Set `CAMERA_INDEX=rtsp://user:pass@192.168.1.50:554/stream` in `.env`.

That's it — `ThreadedOpenCVCamera` already accepts strings. (Or write a `RTSPCamera` adapter that uses `gstreamer` for lower latency.)

### Add a Discord notifier alongside Telegram

1. Implement `DiscordNotifier` with the `NotifierPort` shape.
2. Either wrap both in a `CompositeNotifier` that broadcasts to all, or have the container construct both and inject them separately. The surveillance service holds one `NotifierPort` reference — a small refactor to accept a list is the only application-layer change.

### Add hysteresis to the state machine

1. Edit `domain/state_machine.py::next_state`:
   ```python
   def next_state(current, incoming):
       if incoming is ThreatLevel.SAFE and current is ThreatLevel.CRITICAL:
           return ThreatLevel.WARNING   # require WARNING before SAFE
       return incoming
   ```
2. Add a test in `test_state_machine.py`.

No other file changes. The service automatically picks up the new behaviour.

### Persist events to SQLite

1. Implement `SQLiteEventLog` with `append(AlertEvent)`.
2. Swap in `container.py`: `event_log = SQLiteEventLog(...)`.

The dispatcher and tests are unchanged (they accept `EventLogPort`).

---

## 15. Troubleshooting

### "Python is not on PATH"

`run.bat` checked `where python` and got nothing. Install Python 3.10+ from https://www.python.org/downloads/ and ensure "Add Python to PATH" is checked.

### "dlib install fails" / "face_recognition install fails"

You need C++ build tools. On Windows: install **Visual Studio 2022 Build Tools** with the "Desktop development with C++" workload. Then re-run `run.bat`. **Alternatively**, do nothing — the app runs in null-recognizer mode. Intruders are still detected; the GUI just shows "Face recognition unavailable" in the activity log.

### "Camera read failed" / black video panel

* Verify `CAMERA_INDEX`. Default `0` is the first webcam; try `1` or `2` if you have multiple.
* On Windows the first cv2 capture is slow (1–2 s). The reader thread retries quietly.
* If you're using an RTSP URL, check the network and credentials. Watch `logs/fess.log` for `cv2` errors.

### Telegram bot "OFFLINE"

* Check `TELEGRAM_TOKEN` and `CHAT_ID` in `.env`.
* Verify internet connectivity.
* Watch `logs/fess.log` for the `Telegram Bot Thread Crashed` line — the bot thread retries every 5 s.

### "Detector failed" repeatedly in the activity log

The YOLO inference raised. Common causes: insufficient memory, corrupted weights, CUDA mismatch. Try deleting `yolov8n-pose.pt` and re-running — `ultralytics` will re-download.

### App crashes on startup with "Failed to load model"

`yolov8n-pose.pt` couldn't load. Possible fixes:

1. Delete the file and let `ultralytics` re-download.
2. Set `MODEL_PATH=yolov8n.pt` (detection-only, but you lose the pose-based ROI breach logic).

### Tests fail with "No module named pytest"

```bash
pip install pytest
```

### "tkinter not found"

On Linux: `sudo apt-get install python3-tk`. On Windows / macOS the official Python installers include it.

---

## 16. FAQ

**Q. Where is the original `src/config.py`, `src/detector.py`, etc.?**
They're still on disk untouched so that v1 git history still makes sense. Delete `src/config.py`, `src/detector.py`, `src/face_auth.py`, `src/notifier.py` once you've confirmed the new version works on your machine. The new code lives entirely under `src/fess/`.

**Q. Why does the detector force `name = "Unknown"`?**
The v1 detector explicitly disabled the per-frame face-recognition call (the comment in the original read "FACE RECOGNITION DISABLED"). We preserved that exact behaviour. The `face_recognizer` is wired into the constructor so it's easy to re-enable: call `self.face_recognizer.identify(frame, face_bbox)` inside the per-detection loop and pass the result into `Person(name=..., is_authorized=...)`.

**Q. Why `winsound_alarm.py` instead of `pygame_alarm.py`?**
The original code uses `winsound` (Python stdlib, Windows-only). Renaming the file to match what's inside it is honest. If you want a cross-platform alarm, add a `pygame_alarm.py` next to it and swap in `container.py`.

**Q. Why is the ROI hard-coded in settings.py and not in .env?**
Polygons-in-env vars get gnarly fast. The right next step is a JSON env var or a UI tool to draw the polygon over a live frame. For now, edit the `roi_points` tuple in `src/fess/config/settings.py`.

**Q. Why is `loguru` gone?**
The v1 code mixed `loguru` and stdlib `logging` calls. The refactor standardises on stdlib `logging` because it has no third-party dependency, integrates with every other library, and supports rotating handlers natively. If you want loguru's nicer formatting, install it and add a `loguru` handler in `logging_setup.py`.

**Q. Can I run FESS headless (no GUI)?**
The service is fully usable without the GUI. Build a script:
```python
from fess.container import build_container
c = build_container()
try:
    while True:
        c.surveillance.process_once()
finally:
    c.shutdown()
```
This is the foundation for a future "server mode" — the surveillance loop doesn't care that no one's watching.

**Q. How do I add a webhook (Slack, Discord, etc.)?**
Implement `NotifierPort` (`is_online`, `is_armed`, `start`, `stop`, `send_alert`). Inject it in `container.py`. See "How to extend" §14.

**Q. Where are the cooldown / sensitivity values stored across restarts?**
They're not. The GUI sliders mutate the in-memory service. Restart → values reset to `.env` defaults. To persist, add an `app_state.json` file in `logs/` and load/save it from the settings view.

**Q. Why does the GUI use `after(10, ...)` and not a worker thread?**
Tkinter widgets are not thread-safe. Driving updates from `after()` keeps everything on the Tk thread by design. If detection on the Tk thread ever becomes a UI-jank problem, move `process_once()` into a worker thread that publishes frames via the event bus, and have the GUI consume from a queue.
