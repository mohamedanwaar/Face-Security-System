"""Locate / lazy-download a YOLO model file.

Ultralytics already auto-downloads weights it doesn't find, so this
helper only resolves the path and prefers a local copy at the project
root when one exists (matches the legacy ``yolov8n-pose.pt`` shipping
alongside ``main.py``).
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def resolve_model_path(
    model_name: str,
    project_root: Path,
    models_dir: Optional[Path] = None,
) -> str:
    """Return a path that ``ultralytics.YOLO(...)`` should consume.

    Priority:
      1. ``project_root/<model_name>`` (legacy location)
      2. ``models_dir/<model_name>``
      3. ``model_name`` as-is (lets ultralytics handle download).
    """
    candidates = [project_root / model_name]
    if models_dir is not None:
        candidates.append(models_dir / model_name)

    for path in candidates:
        if path.exists():
            logger.info("Using local model weights at %s", path)
            return str(path)

    logger.info("Model %s not found locally; ultralytics will download it", model_name)
    return model_name
