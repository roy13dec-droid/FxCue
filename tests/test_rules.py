import pytest

from fxcue import Cue, Event
from fxcue.rules import Rule, space_cues
from fxcue.styles import STYLES, get_style


def _apply(style, event):
    return [c for r in get_style(style).rules for c in r.apply(event)]


def test_scene_rule_energetic():
    cues = _apply("energetic", Event(2.0, "scene_change", 1.0, "scenes"))
    assert {c.effect for c in cues} == {"transition", "whoosh_sfx"}
    assert all(c.time == 2.0 and c.reason == "scene change" and c.source == "scenes" for c in cues)


def test_strong_loud_punch_zoom():
    weak = _apply("energetic", Event(1.0, "loud_peak", 0.5, "loudness"))
    strong = _apply("energetic", Event(1.0, "loud_peak", 0.95, "loudness"))
    assert "zoom_in" in {c.effect for c in weak}
    assert "punch_zoom" in {c.effect for c in strong}
    assert "zoom_in" not in {c.effect for c in strong}


def test_min_strength_filters():
    rule = Rule("onset", ["shake"], min_strength=0.6)
    assert rule.apply(Event(1.0, "onset", 0.5, "beats")) == []
    assert rule.apply(Event(1.0, "other", 0.9, "beats")) == []
    assert len(rule.apply(Event(1.0, "onset", 0.7, "beats"))) == 1


def test_spacing_keeps_strongest():
    cues = [
        Cue(1.0, "zoom_in", 0.5, "loud moment", "loudness"),
        Cue(1.4, "shake", 0.9, "strong hit", "beats"),
    ]
    kept = space_cues(cues, min_gap=1.5, max_per_minute=60, duration=10)
    assert [(c.time, c.effect) for c in kept] == [(1.4, "shake")]


def test_never_two_visuals_same_time():
    cues = [
        Cue(2.0, "transition", 1.0, "scene change", "scenes"),
        Cue(2.0, "flash", 0.9, "music beat", "beats"),
        Cue(2.0, "whoosh_sfx", 0.7, "scene change", "scenes"),
    ]
    kept = space_cues(cues, min_gap=0.0, max_per_minute=60, duration=10)
    assert [c.effect for c in kept if c.is_visual] == ["transition"]
    assert "whoosh_sfx" in {c.effect for c in kept}


def test_orphan_audio_dropped_with_its_visual():
    cues = [
        Cue(2.0, "transition", 0.5, "scene change", "scenes"),
        Cue(2.0, "whoosh_sfx", 0.5, "scene change", "scenes"),
        Cue(2.5, "zoom_in", 0.9, "loud moment", "loudness"),
    ]
    kept = space_cues(cues, min_gap=1.5, max_per_minute=60, duration=10)
    assert [c.effect for c in kept] == ["zoom_in"]


def test_per_minute_cap():
    calm = get_style("calm")
    events = [Event(i * 0.6, "scene_change", 1.0, "scenes") for i in range(100)]
    cues = [c for e in events for r in calm.rules for c in r.apply(e)]
    kept = space_cues(cues, calm.min_gap, calm.max_per_minute, duration=60)
    assert len([c for c in kept if c.is_visual]) <= calm.max_per_minute


def test_styles_exist():
    assert set(STYLES) == {"calm", "energetic", "vlog"}


def test_unknown_style_raises():
    with pytest.raises(ValueError, match="calm"):
        get_style("wild")


def test_loud_moment_outranks_nearby_beat_flash():
    """A real loud moment matters more than a decorative beat effect, even a 'stronger' one."""
    style = get_style("energetic")
    events = [Event(5.7, "loud_peak", 0.58, "loudness"), Event(5.8, "beat", 1.0, "beats")]
    cues = [c for e in events for r in style.rules for c in r.apply(e)]
    kept = space_cues(cues, style.min_gap, style.max_per_minute, duration=16)
    assert [c.effect for c in kept if c.is_visual] == ["zoom_in"]


def test_rule_priorities():
    assert Rule("scene_change", ["transition"]).priority > Rule("loud_peak", ["zoom_in"]).priority
    assert Rule("loud_peak", ["zoom_in"]).priority > Rule("onset", ["shake"]).priority
    assert Rule("onset", ["shake"]).priority > Rule("beat", ["flash"]).priority


# Suggested by @drunk_vibecoder: the "seam" between accepted cues and a re-planned range.

def test_seam_kept_zoom_blocks_new_cue_one_second_later():
    """Accepted zoom at 0:41, fresh cue proposed at 0:42 -> no double zoom."""
    kept = [Cue(41.0, "zoom_in", 0.3, "loud moment", "user")]
    new = [Cue(42.0, "zoom_in", 1.0, "loud moment", "loudness"),
           Cue(42.0, "impact_sfx", 1.0, "loud moment", "loudness")]
    assert space_cues(new, min_gap=1.5, max_per_minute=20, duration=60, locked=kept) == []


def test_seam_new_cue_allowed_once_past_min_gap():
    kept = [Cue(41.0, "zoom_in", 0.3, "loud moment", "user")]
    new = [Cue(42.5, "zoom_in", 1.0, "loud moment", "loudness")]
    assert space_cues(new, min_gap=1.5, max_per_minute=20, duration=60, locked=kept) == new


def test_seam_kept_cues_count_toward_per_minute_limit():
    kept = [Cue(float(t), "zoom_in", 0.5, "loud moment", "user") for t in range(0, 60, 10)]  # 6 in minute 0
    new = [Cue(5.0, "flash", 1.0, "music beat", "beats")]
    calm = get_style("calm")  # max 6 visual cues per minute
    assert space_cues(new, 0.0, calm.max_per_minute, duration=60, locked=kept) == []
