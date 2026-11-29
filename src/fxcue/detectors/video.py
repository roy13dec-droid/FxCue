"""Video detectors: scene changes (PySceneDetect)."""

from __future__ import annotations

from ..media import MediaError
from ..models import Event


def _seconds(timecode) -> float:
    # PySceneDetect 0.7 has a ``seconds`` property; 0.6 only has ``get_seconds()``.
    secs = getattr(timecode, "seconds", None)
    return float(secs if secs is not None else timecode.get_seconds())


class SceneDetector:
    """Hard cuts between shots, using PySceneDetect's content detector.

    ``threshold`` is PySceneDetect's content threshold (lower finds more cuts).
    Each cut is reported at the first frame of the new shot; the start of the video
    is not a cut.
    """

    name = "scenes"
    needs = "video"

    def __init__(self, threshold: float = 27.0, min_scene_len: float = 0.5):
        self.threshold = threshold
        self.min_scene_len = min_scene_len

    def detect(self, media) -> list[Event]:
        from scenedetect import ContentDetector, SceneManager, open_video

        try:
            video = open_video(media.path)
        except Exception as exc:  # PySceneDetect raises several types
            raise MediaError(f"Could not read video frames from {media.path}: {exc}") from exc
        fps = float(video.frame_rate) or 25.0
        manager = SceneManager()
        manager.add_detector(
            ContentDetector(threshold=self.threshold,
                            min_scene_len=max(1, int(round(self.min_scene_len * fps))))
        )
        manager.detect_scenes(video, show_progress=False)
        scenes = manager.get_scene_list(start_in_scene=True)
        return [
            Event(_seconds(start), "scene_change", 1.0, self.name,
                  "The picture changes completely here: a new shot starts")
            for start, _end in scenes[1:]
        ]
