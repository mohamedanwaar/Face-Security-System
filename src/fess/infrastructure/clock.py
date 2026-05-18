"""System-clock adapter for the ClockPort protocol."""

from __future__ import annotations

import time


class SystemClock:
    """Wraps ``time.time`` so tests can swap it for a fake."""

    def now(self) -> float:
        return time.time()
