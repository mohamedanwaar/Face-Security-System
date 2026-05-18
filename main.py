"""Falcon Eye Security System — entry point.

Thin: builds the composition root and hands it to the GUI. Every
import, every decision and every side-effect lives behind the
container.
"""

from __future__ import annotations

import os
import sys

# Make ``src/`` importable when launched directly with ``python main.py``.
_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from fess.container import build_container  # noqa: E402
from fess.presentation.app import run_app  # noqa: E402


def main() -> int:
    container = build_container()
    try:
        run_app(container)
    finally:
        container.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
