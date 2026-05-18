"""Immutable value objects used across the domain.

These types are pure data with light validation. They carry no behaviour
that requires I/O, so they are safe to import from any layer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence, Tuple


@dataclass(frozen=True)
class Confidence:
    """A model-confidence score in [0.0, 1.0]."""

    value: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.value <= 1.0:
            raise ValueError(f"Confidence must be within [0,1], got {self.value}")

    def __float__(self) -> float:
        return self.value


@dataclass(frozen=True)
class BoundingBox:
    """Axis-aligned bounding box in pixel coordinates."""

    x1: int
    y1: int
    x2: int
    y2: int

    @property
    def width(self) -> int:
        return self.x2 - self.x1

    @property
    def height(self) -> int:
        return self.y2 - self.y1

    def as_tuple(self) -> Tuple[int, int, int, int]:
        return (self.x1, self.y1, self.x2, self.y2)


@dataclass(frozen=True)
class ROI:
    """Region of Interest expressed as normalized polygon points (x, y in [0,1])."""

    points: Tuple[Tuple[float, float], ...]

    def __post_init__(self) -> None:
        if len(self.points) < 3:
            raise ValueError("ROI requires at least 3 points")
        for (x, y) in self.points:
            if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
                raise ValueError(f"ROI point out of range: ({x},{y})")

    @classmethod
    def from_sequence(cls, points: Sequence[Tuple[float, float]]) -> "ROI":
        return cls(points=tuple((float(x), float(y)) for x, y in points))


@dataclass(frozen=True)
class FaceEncoding:
    """Wrapper for a face-recognition embedding plus its label."""

    name: str
    # A 128-d numpy array in dlib's standard encoding; kept as a tuple to stay
    # framework-agnostic at the domain layer.
    vector: Tuple[float, ...] = field(default_factory=tuple)
