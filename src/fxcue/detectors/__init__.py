"""Detectors find moments in a video (scene changes, loud peaks, beats) and emit Events."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol, runtime_checkable

import numpy as np

from ..models import Event


@dataclass
class Media:
    """What detectors receive: the file path, decoded mono audio (or None) and duration."""

    path: str
    audio: tuple[np.ndarray, int] | None
    duration: float


@runtime_checkable
class Detector(Protocol):
    name: str
    needs: Literal["audio", "video"]

    def detect(self, media: Media) -> list[Event]: ...


from .audio import BeatDetector, LoudnessDetector  # noqa: E402
from .video import SceneDetector  # noqa: E402

__all__ = ["BeatDetector", "Detector", "LoudnessDetector", "Media", "SceneDetector"]
