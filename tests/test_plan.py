import pytest

import fxcue
from fxcue import Event, Plan
from fxcue.rules import Rule


def test_plan_cuts_video(cuts_video):
    plan = fxcue.plan(str(cuts_video))
    assert isinstance(plan, Plan) and plan.style == "energetic"
    assert abs(plan.duration - 6.0) < 0.1
    transitions = [c.time for c in plan.cues if c.effect == "transition"]
    assert len(transitions) == 2
    assert abs(transitions[0] - 2.0) < 0.1 and abs(transitions[1] - 4.0) < 0.1
    assert {c.effect for c in plan.cues if c.effect != "transition"} == {"whoosh_sfx"}


def test_plan_no_audio(noaudio_video):
    plan = fxcue.plan(str(noaudio_video))
    assert [c.effect for c in plan.cues if c.is_visual] == ["transition"]


def test_plan_short_video_empty(short_video):
    plan = fxcue.plan(str(short_video))
    assert plan.cues == []
    assert plan.to_dict()["cues"] == []


def test_plan_calm_style(bursts_video):
    plan = fxcue.plan(str(bursts_video), style="calm")
    assert plan.style == "calm"
    assert all(c.effect in {"transition", "zoom_in"} for c in plan.cues)


def test_plan_missing_file():
    with pytest.raises(FileNotFoundError):
        fxcue.plan("does-not-exist.mp4")


def test_custom_rules_replace_style_rules(cuts_video):
    plan = fxcue.plan(str(cuts_video), rules=[Rule("scene_change", ["flash"])])
    assert {c.effect for c in plan.cues} == {"flash"}


class FakeDetector:
    name = "fake"
    needs = "video"

    def detect(self, media):
        return [Event(0.2, "scene_change", 1.0, self.name)]


def test_custom_detector_passed(short_video):
    plan = fxcue.plan(str(short_video), detectors=[FakeDetector()])
    assert [(c.time, c.effect, c.source) for c in plan.cues if c.is_visual] == [
        (0.2, "transition", "fake")
    ]


def test_custom_detector_registered(short_video):
    fxcue.register_detector(FakeDetector())
    try:
        plan = fxcue.plan(str(short_video))
        assert any(c.source == "fake" for c in plan.cues)
    finally:
        fxcue.unregister_detector("fake")
    assert not any(c.source == "fake" for c in fxcue.plan(str(short_video)).cues)


def test_plan_live_webm(live_webm):
    plan = fxcue.plan(str(live_webm))
    assert abs(plan.duration - 3.0) < 0.15


# --- re-planning part of a video (start / end / keep) ---

from fxcue import Cue  # noqa: E402


def test_plan_range_only_suggests_inside_range(cuts_video):
    plan = fxcue.plan(str(cuts_video), start=3.0)
    assert [round(c.time, 1) for c in plan.cues if c.is_visual] == [4.0]


def test_plan_keep_preserves_accepted_cues(cuts_video):
    accepted = Cue(1.0, "flash", 0.9, "my pick", "user")
    plan = fxcue.plan(str(cuts_video), start=3.0, keep=[accepted])
    assert accepted in plan.cues
    assert [round(c.time, 1) for c in plan.cues if c.is_visual] == [1.0, 4.0]


def test_plan_keep_accepts_a_previous_plan(cuts_video):
    first = fxcue.plan(str(cuts_video), end=3.0)
    again = fxcue.plan(str(cuts_video), start=3.0, keep=first)
    assert all(c in again.cues for c in first.cues)
    assert {round(c.time, 1) for c in again.cues if c.is_visual} == {2.0, 4.0}


def test_kept_cue_wins_over_new_suggestion_nearby(cuts_video):
    accepted = Cue(3.5, "zoom_in", 0.2, "my pick", "user")
    plan = fxcue.plan(str(cuts_video), start=3.0, keep=[accepted])
    visuals = [(c.time, c.effect) for c in plan.cues if c.is_visual]
    assert visuals == [(3.5, "zoom_in")]  # 4.0 transition is within 1.5 s of a kept cue
    assert not any(c.effect == "whoosh_sfx" for c in plan.cues)


def test_keep_drops_cues_past_new_end_of_video(cuts_video):
    past_end = Cue(9.0, "flash", 1.0, "old outro", "user")
    plan = fxcue.plan(str(cuts_video), keep=[past_end])
    assert past_end not in plan.cues


def test_invalid_range_raises(cuts_video):
    with pytest.raises(ValueError):
        fxcue.plan(str(cuts_video), start=4.0, end=2.0)
    with pytest.raises(ValueError):
        fxcue.plan(str(cuts_video), start=-1.0)


def test_plan_cues_have_explanations(cuts_video, bursts_video):
    for path in (cuts_video, bursts_video):
        plan = fxcue.plan(str(path))
        assert plan.cues and all(c.explanation for c in plan.cues)


def test_custom_detector_without_detail_gets_default_explanation(short_video):
    plan = fxcue.plan(str(short_video), detectors=[FakeDetector()])
    assert plan.cues[0].explanation  # falls back to a generic sentence for the event kind
