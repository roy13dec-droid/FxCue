"""The main entry point: video in, effects plan out."""

from __future__ import annotations

from os import PathLike
from pathlib import Path

from .detectors import BeatDetector, Detector, LoudnessDetector, Media, SceneDetector
from .media import load_audio, probe_duration
from .models import Cue, Plan
from .rules import Rule, space_cues
from .styles import Style, get_style

_registered: list[Detector] = []


def default_detectors() -> list[Detector]:
    """The built-in detectors plus any added with :func:`register_detector`."""
    return [SceneDetector(), LoudnessDetector(), BeatDetector(), *_registered]


def register_detector(detector: Detector) -> None:
    """Add a detector that every later :func:`plan` call uses by default."""
    if not isinstance(detector, Detector):
        raise TypeError("A detector needs `name`, `needs` ('audio' or 'video') and `detect(media)`.")
    unregister_detector(detector.name)
    _registered.append(detector)


def unregister_detector(name: str) -> None:
    """Remove a detector added with :func:`register_detector` (no error if absent)."""
    _registered[:] = [d for d in _registered if d.name != name]


def plan(
    path: str | PathLike,
    style: str | Style = "energetic",
    detectors: list[Detector] | None = None,
    rules: list[Rule] | None = None,
) -> Plan:
    """Analyse a video and return an effects plan.

    Args:
        path: video file to analyse.
        style: ``"calm"``, ``"energetic"`` (default), ``"vlog"`` or a custom :class:`Style`.
        detectors: replaces the default detectors when given.
        rules: replaces the style's rules (the style's spacing limits still apply).
    """
    path = str(path)
    if not Path(path).is_file():
        raise FileNotFoundError(f"Video file not found: {path}")
    chosen = get_style(style)
    dets = list(detectors) if detectors is not None else default_detectors()

    duration = probe_duration(path)
    audio = load_audio(path) if any(d.needs == "audio" for d in dets) else None
    media = Media(path, audio, duration)

    events = [e for d in dets for e in d.detect(media) if 0.0 <= e.time <= duration]
    active_rules = rules if rules is not None else chosen.rules
    cues: list[Cue] = [c for e in events for r in active_rules for c in r.apply(e)]
    cues = space_cues(cues, chosen.min_gap, chosen.max_per_minute, duration)
    return Plan(duration, chosen.name, cues)
