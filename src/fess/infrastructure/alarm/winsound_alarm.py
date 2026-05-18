"""Windows ``winsound``-based siren (concrete :class:`AlarmPort`).

The legacy implementation uses :pymod:`winsound` from the Python
standard library on Windows. This adapter preserves that behaviour and
adds a graceful no-op fallback on non-Windows hosts so the test suite
still runs on Linux/macOS.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

try:
    import winsound  # type: ignore

    _AVAILABLE = True
except Exception:  # noqa: BLE001
    winsound = None  # type: ignore[assignment]
    _AVAILABLE = False


class WinsoundAlarm:
    """Plays ``siren.wav`` asynchronously when CRITICAL is reached."""

    def __init__(self, siren_path: Optional[Path] = None) -> None:
        self.siren_path = Path(siren_path) if siren_path else Path("siren.wav")

    # ------------------------------------------------------------------
    def play(self) -> None:
        if not _AVAILABLE:
            return
        try:
            winsound.PlaySound(
                str(self.siren_path),
                winsound.SND_FILENAME | winsound.SND_ASYNC,  # type: ignore[union-attr]
            )
        except Exception:  # noqa: BLE001
            logger.debug("Siren play failed (non-fatal)", exc_info=True)

    def stop(self) -> None:
        if not _AVAILABLE:
            return
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)  # type: ignore[union-attr]
        except Exception:  # noqa: BLE001
            pass
