"""Allow ``python -m fess`` (and the ``fess`` console-script)."""

from __future__ import annotations

import sys

from .container import build_container
from .presentation.app import run_app


def main() -> int:
    container = build_container()
    try:
        run_app(container)
    finally:
        container.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
