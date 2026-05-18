"""Tk-thread marshalling for events emitted by the surveillance service.

The service publishes events from whichever thread happens to be
running the main loop. Tk widgets must be touched only from the Tk
thread, so this module wraps an :class:`EventBus` and marshals each
event onto the Tk thread via ``Tk.after(0, ...)``.
"""

from __future__ import annotations

from typing import Any, Callable

from ..application.events import EventBus


class TkEventBridge:
    """Subscribe widget callbacks to bus topics, dispatch on the Tk thread."""

    def __init__(self, root, bus: EventBus) -> None:
        self._root = root
        self._bus = bus

    def on(self, topic: str, handler: Callable[[Any], None]) -> None:
        def _marshal(payload: Any) -> None:
            try:
                self._root.after(0, lambda: handler(payload))
            except Exception:  # noqa: BLE001
                # Window may already be torn down; ignore.
                pass

        self._bus.subscribe(topic, _marshal)
