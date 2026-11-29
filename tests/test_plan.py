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
