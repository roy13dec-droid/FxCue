"""Named styles: which rules apply and how dense the effects may be."""

from __future__ import annotations

from dataclasses import dataclass

from .rules import Rule


@dataclass
class Style:
    name: str
    rules: list[Rule]
    min_gap: float  # seconds between visual effects
    max_per_minute: int  # visual effects per minute of video


STYLES: dict[str, Style] = {
    "calm": Style(
        "calm",
        [
            Rule("scene_change", ["transition"]),
            Rule("loud_peak", ["zoom_in"], min_strength=0.7),
        ],
        min_gap=4.0,
        max_per_minute=6,
    ),
    "energetic": Style(
        "energetic",
        [
            Rule("scene_change", ["transition", "whoosh_sfx"]),
            Rule("loud_peak", ["zoom_in"], strong_effect="punch_zoom"),
            Rule("loud_peak", ["impact_sfx"], min_strength=0.85),
            Rule("onset", ["shake"], min_strength=0.6),
            Rule("beat", ["flash"], min_strength=0.8),
        ],
        min_gap=1.5,
        max_per_minute=20,
    ),
    "vlog": Style(
        "vlog",
        [
            Rule("scene_change", ["transition", "whoosh_sfx"]),
            Rule("loud_peak", ["zoom_in"]),
        ],
        min_gap=2.5,
        max_per_minute=12,
    ),
}


def get_style(style: str | Style) -> Style:
    if isinstance(style, Style):
        return style
    try:
        return STYLES[style]
    except KeyError:
        raise ValueError(
            f"Unknown style {style!r}. Choose one of: {', '.join(STYLES)}"
        ) from None
