"""Rules turn detector Events into effect Cues; the spacing pass keeps plans uncluttered."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .models import EFFECTS, Cue, Event

REASONS = {
    "scene_change": "scene change",
    "loud_peak": "loud moment",
    "beat": "music beat",
    "onset": "strong hit",
}

#: Used when a detector gives no detail of its own.
DEFAULT_EXPLANATIONS = {
    "scene_change": "A new shot starts here",
    "loud_peak": "Noticeably louder than the rest of the clip",
    "beat": "On the beat of the music",
    "onset": "A sharp hit in the sound",
}

#: Suggested effect lengths in seconds (apps may ignore them).
DEFAULT_DURATIONS = {
    "transition": 0.5,
    "zoom_in": 0.4,
    "punch_zoom": 0.25,
    "shake": 0.3,
    "flash": 0.1,
    "whoosh_sfx": 0.6,
    "impact_sfx": 0.4,
}

#: When cues collide, the higher priority wins: story beats before decoration.
PRIORITIES = {"scene_change": 3, "loud_peak": 2, "onset": 1, "beat": 0}

PAIR_WINDOW = 0.1  # seconds: an audio cue this close to a visual cue from the same source belongs to it


@dataclass
class Rule:
    """When an event of ``kind`` with at least ``min_strength`` occurs, suggest ``effects``.

    If ``strong_effect`` is set and the event's strength is at least ``strong_at``, the first
    visual effect in ``effects`` is replaced by ``strong_effect``.
    """

    kind: str
    effects: list[str]
    min_strength: float = 0.0
    strong_effect: str | None = None
    strong_at: float = 0.85
    durations: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_DURATIONS))
    priority: int | None = None  # defaults from PRIORITIES by event kind (1 for custom kinds)

    def __post_init__(self) -> None:
        if self.priority is None:
            self.priority = PRIORITIES.get(self.kind, 1)
        for name in [*self.effects, *([self.strong_effect] if self.strong_effect else [])]:
            if name not in EFFECTS:
                raise ValueError(f"Unknown effect {name!r} in rule for {self.kind!r}")

    def apply(self, event: Event) -> list[Cue]:
        if event.kind != self.kind or event.strength < self.min_strength:
            return []
        effects = list(self.effects)
        if self.strong_effect and event.strength >= self.strong_at:
            for i, name in enumerate(effects):
                if name not in ("whoosh_sfx", "impact_sfx"):
                    effects[i] = self.strong_effect
                    break
        reason = REASONS.get(event.kind, event.kind.replace("_", " "))
        explanation = event.detail or DEFAULT_EXPLANATIONS.get(event.kind, reason.capitalize())
        return [
            Cue(event.time, name, event.strength, reason, event.source,
                duration=self.durations.get(name, 0.0), priority=self.priority,
                explanation=explanation)
            for name in effects
        ]


def space_cues(cues: list[Cue], min_gap: float, max_per_minute: int, duration: float,
               locked: list[Cue] | tuple = ()) -> list[Cue]:
    """Remove collisions so effects never pile up.

    ``locked`` cues (ones the user already accepted) are never removed: they are not
    returned, but new cues must keep their distance from them and they count towards
    the per-minute limit.

    1. Visual cues are accepted by priority, then strength; a visual cue is dropped if an accepted one is
       within ``min_gap`` seconds (and two visual cues never share a moment).
    2. In each minute of the video at most ``max_per_minute`` visual cues survive (strongest kept).
    3. An audio cue paired with a visual cue (same source, within 0.1 s) survives only if that
       visual cue survived; an unpaired audio cue survives unless a visual cue sits on top of it.
       At most one audio cue is kept per 0.1 s.
    """
    visuals = [c for c in cues if c.is_visual]
    audios = [c for c in cues if not c.is_visual]

    locked_visuals = [c for c in locked if c.is_visual]
    accepted: list[Cue] = list(locked_visuals)
    for cue in sorted(visuals, key=lambda c: (-c.priority, -c.strength, c.time)):
        if all(abs(cue.time - a.time) >= max(min_gap, 1e-6) for a in accepted):
            accepted.append(cue)

    by_minute: dict[int, list[Cue]] = defaultdict(list)
    for cue in accepted:
        if cue not in locked_visuals:
            by_minute[int(cue.time // 60)].append(cue)
    locked_per_minute: dict[int, int] = defaultdict(int)
    for cue in locked_visuals:
        locked_per_minute[int(cue.time // 60)] += 1
    kept_visuals: list[Cue] = []
    for minute, bucket in by_minute.items():
        bucket.sort(key=lambda c: (-c.priority, -c.strength, c.time))
        kept_visuals.extend(bucket[:max(0, max_per_minute - locked_per_minute[minute])])

    def near(a: Cue, b: Cue) -> bool:
        return abs(a.time - b.time) <= PAIR_WINDOW

    kept_audio: list[Cue] = []
    for cue in sorted(audios, key=lambda c: (-c.strength, c.time)):
        partners = [v for v in visuals if v.source == cue.source and near(v, cue)]
        if partners:
            keep = any(v in kept_visuals for v in partners)
        else:
            keep = not any(near(v, cue) for v in kept_visuals + locked_visuals)
        locked_audio = [a for a in locked if not a.is_visual]
        if keep and not any(near(a, cue) for a in kept_audio + locked_audio):
            kept_audio.append(cue)

    return sorted(kept_visuals + kept_audio, key=lambda c: (c.time, not c.is_visual))
