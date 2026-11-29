"""Video detectors: scene changes (PySceneDetect)."""

from __future__ import annotations

from ..models import Event


class SceneDetector:
    """Hard cuts between shots, using PySceneDetect's content detector."""

    name = "scenes"
    needs = "video"

    def __init__(self, threshold: float = 27.0):
        self.threshold = threshold

    def detect(self, media) -> list[Event]:
        raise NotImplementedError  # implemented in Task 4
