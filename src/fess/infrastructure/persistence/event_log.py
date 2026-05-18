"""Append-only JSONL alert log."""

from __future__ import annotations

import json
import logging
import threading
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from ...domain.entities import AlertEvent

logger = logging.getLogger(__name__)


class JSONLEventLog:
    """Writes one JSON object per line to ``logs/events.jsonl``."""

    def __init__(self, logs_dir: Path) -> None:
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.logs_dir / "events.jsonl"
        self._lock = threading.Lock()

    def append(self, event: AlertEvent) -> None:
        record = asdict(event)
        # Make the timestamp JSON-serialisable.
        if isinstance(record.get("timestamp"), datetime):
            record["timestamp"] = record["timestamp"].isoformat()
        if hasattr(event.threat_level, "value"):
            record["threat_level"] = event.threat_level.value
        try:
            line = json.dumps(record, ensure_ascii=False)
        except Exception:  # noqa: BLE001
            logger.exception("Could not serialize AlertEvent")
            return
        try:
            with self._lock, self.path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except Exception:  # noqa: BLE001
            logger.exception("Could not append to event log")
