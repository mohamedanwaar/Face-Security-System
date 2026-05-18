"""Single source of truth for configuration.

Loads from environment variables (and a ``.env`` file if python-dotenv
is installed). Uses ``pydantic-settings`` when available, otherwise
falls back to a hand-rolled dataclass with the same surface area. This
keeps the dependency optional so the test suite stays minimal.

All paths are resolved relative to the project root (the directory that
contains ``main.py``).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Tuple, Union

# Project root — this file lives at src/fess/config/settings.py.
PROJECT_ROOT: Path = Path(__file__).resolve().parents[3]

# ---------------------------------------------------------------------------
# .env loading (no hard dependency on python-dotenv at runtime).
# ---------------------------------------------------------------------------
try:
    from dotenv import load_dotenv  # type: ignore

    load_dotenv(PROJECT_ROOT / ".env", override=False)
except Exception:  # noqa: BLE001
    # python-dotenv missing — that's fine, env vars still work.
    pass


def _parse_camera_index(raw: str) -> Union[int, str]:
    raw = (raw or "").strip()
    return int(raw) if raw.isdigit() else raw or 0  # type: ignore[return-value]


def _parse_allowed_ids(raw: str) -> List[int]:
    return [int(x.strip()) for x in (raw or "").split(",") if x.strip().isdigit()]


@dataclass(frozen=True)
class Settings:
    """Immutable runtime configuration."""

    # --- Telegram --------------------------------------------------------
    telegram_token: str = ""
    chat_id: str = ""
    allowed_telegram_ids: Tuple[int, ...] = ()

    # --- Camera ----------------------------------------------------------
    camera_index: Union[int, str] = 0
    camera_width: int = 1280
    camera_height: int = 720

    # --- Detection -------------------------------------------------------
    model_path: str = "yolov8n-pose.pt"
    confidence_threshold: float = 0.6
    face_check_interval: int = 5

    # --- Alerting --------------------------------------------------------
    alert_cooldown: int = 30
    siren_file: str = "siren.wav"

    # --- ROI (normalized 0..1) ------------------------------------------
    roi_points: Tuple[Tuple[float, float], ...] = (
        (0.50, 0.20),
        (0.90, 0.20),
        (0.90, 0.85),
        (0.50, 0.85),
    )

    # --- Filesystem ------------------------------------------------------
    project_root: Path = PROJECT_ROOT
    logs_dir: Path = PROJECT_ROOT / "logs"
    models_dir: Path = PROJECT_ROOT / "models"
    known_faces_dir: Path = PROJECT_ROOT / "known_faces"

    # --- Security --------------------------------------------------------
    gui_pin: str = "1234"

    # --- Logging ---------------------------------------------------------
    log_level: str = "INFO"

    # ------------------------------------------------------------------
    @property
    def telegram_enabled(self) -> bool:
        return bool(self.telegram_token) and self.telegram_token != "your_token_here"

    @property
    def chat_id_valid(self) -> bool:
        return bool(self.chat_id) and self.chat_id != "your_chat_id_here"

    # ------------------------------------------------------------------
    def ensure_dirs(self) -> None:
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.known_faces_dir.mkdir(parents=True, exist_ok=True)


def load_settings() -> Settings:
    """Build :class:`Settings` from environment variables. Fail-fast."""
    env = os.environ.get

    settings = Settings(
        telegram_token=env("TELEGRAM_TOKEN", ""),
        chat_id=env("CHAT_ID", ""),
        allowed_telegram_ids=tuple(_parse_allowed_ids(env("ALLOWED_TELEGRAM_IDS", ""))),
        camera_index=_parse_camera_index(env("CAMERA_INDEX", "0")),
        camera_width=int(env("CAMERA_WIDTH", "1280")),
        camera_height=int(env("CAMERA_HEIGHT", "720")),
        model_path=env("MODEL_PATH", "yolov8n-pose.pt"),
        confidence_threshold=float(env("CONFIDENCE_THRESHOLD", "0.6")),
        alert_cooldown=int(env("ALERT_COOLDOWN", "30")),
        siren_file=env("SIREN_FILE", "siren.wav"),
        gui_pin=env("FESS_PIN", "1234"),
        log_level=env("LOG_LEVEL", "INFO"),
    )

    settings.ensure_dirs()
    return settings
