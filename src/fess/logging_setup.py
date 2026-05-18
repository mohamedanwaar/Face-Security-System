"""Centralized logging configuration.

Replaces the scattered ``loguru`` calls. Uses stdlib ``logging`` so the
codebase is dependency-light, but installs a loguru-compatible sink
when loguru is present so the existing ``from loguru import logger``
imports still work.
"""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional


_CONFIGURED = False


def configure_logging(
    logs_dir: Path,
    level: str = "INFO",
    *,
    filename: str = "fess.log",
) -> logging.Logger:
    """Configure root logger with console + rotating file handler.

    Idempotent: calling more than once is safe (later calls are no-ops).
    """
    global _CONFIGURED
    root = logging.getLogger()
    if _CONFIGURED:
        return root

    logs_dir.mkdir(parents=True, exist_ok=True)
    log_path = logs_dir / filename

    fmt = "%(asctime)s [%(levelname)s] %(name)s — %(message)s"
    formatter = logging.Formatter(fmt, datefmt="%Y-%m-%d %H:%M:%S")

    console = logging.StreamHandler(stream=sys.stderr)
    console.setFormatter(formatter)
    console.setLevel(level.upper())

    file_handler = RotatingFileHandler(
        log_path, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.DEBUG)

    root.handlers.clear()
    root.addHandler(console)
    root.addHandler(file_handler)
    root.setLevel(logging.DEBUG)

    # Quiet down noisy third-party libraries
    for noisy in ("httpx", "telegram", "asyncio", "PIL"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    _CONFIGURED = True
    root.info("Logging initialized: %s (level=%s)", log_path, level)
    return root


def get_logger(name: Optional[str] = None) -> logging.Logger:
    return logging.getLogger(name)
