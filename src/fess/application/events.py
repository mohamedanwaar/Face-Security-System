"""Tiny thread-safe event bus used to push events from the surveillance
service to the GUI.

This stays in the application layer because it expresses pure
publish/subscribe semantics — adapters and the GUI both depend on it,
but it depends on nothing.
"""

from __future__ import annotations

import threading
from collections import defaultdict
from typing import Any, Callable, DefaultDict, List


# Topic constants used throughout the app. Keeping them here means the
# surveillance service and the GUI agree on the wire format.
TOPIC_FRAME = "frame"           # payload: (np.ndarray, ThreatLevel)
TOPIC_DETECTIONS = "detections"  # payload: list[Detection]
TOPIC_ALERT = "alert"           # payload: AlertEvent
TOPIC_STATE = "state"           # payload: SystemState
TOPIC_LOG = "log"               # payload: tuple[str, str]  (message, level)
TOPIC_ERROR = "error"           # payload: str


Handler = Callable[[Any], None]


class EventBus:
    """In-process pub/sub. Subscribers are invoked synchronously on the
    publisher's thread — the GUI is expected to marshal back onto the
    Tk thread inside the handler if it needs to.
    """

    def __init__(self) -> None:
        self._handlers: DefaultDict[str, List[Handler]] = defaultdict(list)
        self._lock = threading.Lock()

    def publish(self, topic: str, payload: Any) -> None:
        with self._lock:
            handlers = list(self._handlers.get(topic, ()))
        for handler in handlers:
            try:
                handler(payload)
            except Exception:  # noqa: BLE001 — never let a subscriber crash the publisher
                pass

    def subscribe(self, topic: str, handler: Handler) -> None:
        with self._lock:
            self._handlers[topic].append(handler)

    def unsubscribe(self, topic: str, handler: Handler) -> None:
        with self._lock:
            if handler in self._handlers.get(topic, ()):
                self._handlers[topic].remove(handler)
