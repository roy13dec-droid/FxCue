import json

import pytest

from fxcue import Cue, Event, Plan


def test_cue_rejects_unknown_effect():
    with pytest.raises(ValueError):
        Cue(1.0, "explode", 0.5, "loud moment", "loudness")


def test_event_strength_clamped():
    assert Event(0.0, "x", 1.7, "s").strength == 1.0
    assert Event(0.0, "x", -0.2, "s").strength == 0.0


def test_plan_sorts_cues():
    plan = Plan(10.0, "energetic", [
        Cue(5.0, "zoom_in", 0.5, "loud moment", "loudness"),
        Cue(1.0, "transition", 1.0, "scene change", "scenes"),
    ])
    assert [c.time for c in plan.cues] == [1.0, 5.0]


def test_plan_roundtrip(tmp_path):
    plan = Plan(10.0, "energetic", [
        Cue(1.0, "transition", 1.0, "scene change", "scenes", duration=0.5),
        Cue(1.0, "whoosh_sfx", 0.7, "scene change", "scenes"),
    ])
    d = plan.to_dict()
    assert d["schema_version"] == 1
    assert d["duration"] == 10.0 and d["style"] == "energetic"
    assert json.loads(plan.to_json())["cues"][0]["effect"] == "transition"
    out = tmp_path / "plan.json"
    plan.save(out)
    assert Plan.load(out) == plan


def test_cue_explanation_roundtrip_and_old_json(tmp_path):
    plan = Plan(5.0, "calm", [Cue(1.0, "zoom_in", 0.5, "loud moment", "loudness",
                                  explanation="About 9 dB louder than the rest of the clip")])
    out = tmp_path / "p.json"
    plan.save(out)
    assert Plan.load(out).cues[0].explanation.startswith("About 9 dB")
    old = {"schema_version": 1, "duration": 5.0, "style": "calm",
           "cues": [{"time": 1.0, "effect": "zoom_in", "strength": 0.5,
                     "reason": "loud moment", "source": "loudness", "duration": 0.4}]}
    assert Plan.from_dict(old).cues[0].explanation == ""
