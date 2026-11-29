"""Core data types: detector events, effect cues and the effects plan."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from os import PathLike
from pathlib import Path

SCHEMA_VERSION = 1

VISUAL_EFFECTS = frozenset({"transition", "zoom_in", "punch_zoom", "shake", "flash"})
AUDIO_EFFECTS = frozenset({"whoosh_sfx", "impact_sfx"})
EFFECTS = VISUAL_EFFECTS | AUDIO_EFFECTS


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, float(x)))


@dataclass(frozen=True)
class Event:
    """Something a detector found in the video, e.g. a scene change at 2.0 s."""

    time: float
    kind: str
    strength: float
    source: str
    detail: str = ""  # plain-English, checkable description, e.g. "9 dB louder than the rest"

    def __post_init__(self) -> None:
        object.__setattr__(self, "time", float(self.time))
        object.__setattr__(self, "strength", _clamp(self.strength))


@dataclass(frozen=True)
class Cue:
    """One suggested effect: what, when, how strong, and why."""

    time: float
    effect: str
    strength: float
    reason: str
    source: str
    duration: float = 0.0
    priority: int = 1  # higher wins when cues collide (scene change 3, loud 2, hit 1, beat 0)
    explanation: str = ""  # a sentence a beginner can check by watching/listening

    def __post_init__(self) -> None:
        if self.effect not in EFFECTS:
            raise ValueError(
                f"Unknown effect {self.effect!r}. Valid effects: {', '.join(sorted(EFFECTS))}"
            )
        if not self.reason or not self.source:
            raise ValueError("A cue needs a non-empty reason and source.")
        object.__setattr__(self, "time", round(float(self.time), 3))
        object.__setattr__(self, "strength", round(_clamp(self.strength), 3))
        object.__setattr__(self, "duration", round(float(self.duration), 3))

    @property
    def is_visual(self) -> bool:
        return self.effect in VISUAL_EFFECTS


@dataclass
class Plan:
    """An effects plan for one video. Cues are always kept sorted by time."""

    duration: float
    style: str
    cues: list[Cue] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.duration = round(float(self.duration), 3)
        self.cues = sorted(self.cues, key=lambda c: (c.time, not c.is_visual, c.effect))

    def to_dict(self) -> dict:
        return {
            "schema_version": SCHEMA_VERSION,
            "duration": self.duration,
            "style": self.style,
            "cues": [asdict(c) for c in self.cues],
        }

    def to_json(self, indent: int | None = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    def save(self, path: str | PathLike) -> None:
        Path(path).write_text(self.to_json(), encoding="utf-8")

    @classmethod
    def from_dict(cls, data: dict) -> "Plan":
        version = data.get("schema_version")
        if version != SCHEMA_VERSION:
            raise ValueError(f"Unsupported fxcue schema_version {version!r}")
        return cls(data["duration"], data["style"], [Cue(**c) for c in data["cues"]])

    @classmethod
    def load(cls, path: str | PathLike) -> "Plan":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
