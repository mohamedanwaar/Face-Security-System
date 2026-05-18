"""clowns. — standalone module-health diagnostics.

Run this BEFORE launching the GUI to verify every module is alive:

    python check_modules.py

It does NOT open the GUI. It imports every module, opens the camera
briefly, runs one detector inference, runs one face-recognition
encoding, and prints a PASS/FAIL summary. Use it during the
presentation as proof that each part works.
"""
from __future__ import annotations

import os
import sys
import time
import traceback
from pathlib import Path

# Force UTF-8 on Windows so coloured codes + special chars don't crash cp1252.
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except Exception:
    pass

# Disable ANSI colours when the terminal is unlikely to support them
# (e.g. cmd.exe before Windows 10 build 10586). Keep them by default.
if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
    _NO_COLOR = True
else:
    _NO_COLOR = False

# Make ``src/`` importable when launched directly with ``python check_modules.py``.
_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)


if _NO_COLOR:
    GREEN = RED = YELLOW = CYAN = RESET = ""
else:
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    CYAN = "\033[96m"
    RESET = "\033[0m"


def _ok(label: str, detail: str = "") -> None:
    print(f"  {GREEN}[PASS]{RESET} {label:35s} {detail}")


def _warn(label: str, detail: str = "") -> None:
    print(f"  {YELLOW}[WARN]{RESET} {label:35s} {detail}")


def _fail(label: str, detail: str = "") -> None:
    print(f"  {RED}[FAIL]{RESET} {label:35s} {detail}")


def _section(title: str) -> None:
    print()
    print(f"{CYAN}{'-' * 62}{RESET}")
    print(f"{CYAN}{title}{RESET}")
    print(f"{CYAN}{'-' * 62}{RESET}")


def main() -> int:
    failures = 0
    warnings = 0

    print()
    print(f"{CYAN}{'=' * 62}{RESET}")
    print(f"{CYAN}clowns. — STANDALONE MODULE DIAGNOSTICS{RESET}")
    print(f"{CYAN}{'=' * 62}{RESET}")

    # ------------------------------------------------------------------
    _section("1. Python environment")
    print(f"  Python : {sys.version.split()[0]}")
    print(f"  Cwd    : {os.getcwd()}")

    # ------------------------------------------------------------------
    _section("2. Core libraries")
    for libname in ("cv2", "numpy", "ultralytics", "PIL", "customtkinter"):
        try:
            __import__(libname)
            _ok(libname)
        except Exception as exc:
            _fail(libname, str(exc))
            failures += 1

    # Optional libs
    for libname in ("face_recognition", "dlib", "telegram"):
        try:
            __import__(libname)
            _ok(f"{libname} (optional)")
        except Exception as exc:
            _warn(f"{libname} (optional)", str(exc))
            warnings += 1

    # ------------------------------------------------------------------
    _section("3. Settings + paths")
    try:
        from fess.config.settings import load_settings  # type: ignore
        settings = load_settings()
        _ok("settings loaded")
        print(f"        Project root  : {settings.project_root}")
        print(f"        Logs dir      : {settings.logs_dir}")
        print(f"        Known faces   : {settings.known_faces_dir}")
        print(f"        Model path    : {settings.model_path}")
        print(f"        Camera index  : {settings.camera_index}")
        print(f"        Cooldown      : {settings.alert_cooldown}s")
        print(f"        Confidence    : {settings.confidence_threshold}")
        if settings.telegram_enabled:
            _ok("TELEGRAM_TOKEN", "set in .env")
        else:
            _warn("TELEGRAM_TOKEN", "missing -> phone alerts disabled")
            warnings += 1
        if settings.chat_id_valid:
            _ok("CHAT_ID", "set in .env")
        else:
            _warn("CHAT_ID", "missing -> phone alerts disabled")
            warnings += 1
    except Exception:
        _fail("settings", traceback.format_exc().splitlines()[-1])
        failures += 1
        return 1   # Can't continue without settings

    # ------------------------------------------------------------------
    _section("4. Known-faces folder")
    known_dir = Path(settings.known_faces_dir)
    if not known_dir.exists():
        _fail("known_faces/ exists", str(known_dir))
        failures += 1
    else:
        photos = list(known_dir.glob("*.jpg")) + list(known_dir.glob("*.jpeg")) + list(known_dir.glob("*.png"))
        if photos:
            _ok("known_faces/", f"{len(photos)} photo(s)")
            for p in photos:
                print(f"          • {p.name}")
        else:
            _warn("known_faces/", "empty — add Name.jpg to authorize people")
            warnings += 1

    # ------------------------------------------------------------------
    _section("5. Face recognizer (dlib)")
    try:
        from fess.infrastructure.face.dlib_recognizer import DlibFaceRecognizer  # type: ignore
        fr = DlibFaceRecognizer(known_faces_dir=settings.known_faces_dir)
        if fr.is_available:
            _ok("face_recognition library", "loaded")
            names = getattr(fr, "_names", [])
            if names:
                _ok("known faces encoded", f"{len(names)} -> {names}")
            else:
                _warn("known faces encoded", "0 — recognition will always say 'Unknown'")
                warnings += 1
        else:
            _fail("face_recognition library", "NOT available -> null recognizer will be used")
            failures += 1
    except Exception:
        _fail("DlibFaceRecognizer", traceback.format_exc().splitlines()[-1])
        failures += 1

    # ------------------------------------------------------------------
    _section("6. YOLOv8 detector")
    try:
        from fess.infrastructure.detection.model_loader import resolve_model_path  # type: ignore
        from fess.infrastructure.detection.yolov8_detector import YOLOv8Detector  # type: ignore
        from fess.infrastructure.face.null_recognizer import NullFaceRecognizer  # type: ignore

        model_path = resolve_model_path(
            settings.model_path,
            project_root=settings.project_root,
            models_dir=settings.models_dir,
        )
        if not Path(model_path).exists() and "/" not in str(model_path) and "\\" not in str(model_path):
            _warn("model file", f"{model_path} not on disk — ultralytics will download on first use")
            warnings += 1
        else:
            _ok("model file", str(model_path))

        t0 = time.time()
        detector = YOLOv8Detector(
            model_path=model_path,
            face_recognizer=NullFaceRecognizer(known_faces_dir=settings.known_faces_dir),
            confidence_threshold=settings.confidence_threshold,
        )
        elapsed = time.time() - t0
        _ok("YOLOv8 model loaded", f"({elapsed:.1f}s)")

        # Run inference on a blank frame to be sure the pipeline works
        import numpy as np  # type: ignore
        from fess.domain.value_objects import ROI  # type: ignore
        blank = np.zeros((480, 640, 3), dtype=np.uint8)
        roi = ROI.from_sequence(settings.roi_points)
        t0 = time.time()
        _, dets = detector.detect(blank, roi)
        elapsed = time.time() - t0
        _ok("inference on blank frame", f"({elapsed*1000:.0f}ms, {len(dets)} detections)")
    except Exception:
        _fail("YOLOv8Detector", traceback.format_exc().splitlines()[-1])
        failures += 1

    # ------------------------------------------------------------------
    _section("7. Camera")
    try:
        import cv2  # type: ignore
        cap = cv2.VideoCapture(settings.camera_index)
        if cap.isOpened():
            ok, frame = cap.read()
            if ok and frame is not None:
                h, w = frame.shape[:2]
                _ok("camera open", f"index={settings.camera_index}, {w}x{h}")
            else:
                _warn("camera open", "no frame returned yet (may need a moment)")
                warnings += 1
        else:
            _fail("camera open", f"index={settings.camera_index} could not open")
            failures += 1
        cap.release()
    except Exception:
        _fail("camera", traceback.format_exc().splitlines()[-1])
        failures += 1

    # ------------------------------------------------------------------
    _section("8. Logs directory")
    logs = Path(settings.logs_dir)
    if logs.exists():
        jpgs = list(logs.glob("*.jpg"))
        avis = list(logs.glob("*.avi"))
        evt = logs / "events.jsonl"
        _ok("logs/ exists", str(logs))
        print(f"        Snapshots (.jpg) : {len(jpgs)}")
        print(f"        Clips (.avi)     : {len(avis)}")
        print(f"        events.jsonl     : {'present' if evt.exists() else 'not yet'}")
        print(f"        fess.log         : {'present' if (logs/'fess.log').exists() else 'not yet'}")
    else:
        _warn("logs/ exists", "will be created on first run")
        warnings += 1

    # ------------------------------------------------------------------
    _section("Summary")
    print(f"  Failures : {failures}")
    print(f"  Warnings : {warnings}")
    if failures == 0:
        print(f"\n  {GREEN}ALL MODULES OK.{RESET} You can launch the app with: python main.py")
        if warnings:
            print(f"  ({YELLOW}{warnings} warning(s) — non-fatal, see above.{RESET})")
        return 0
    else:
        print(f"\n  {RED}{failures} FAILURE(S) — fix the items above before launching.{RESET}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
