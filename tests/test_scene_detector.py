from fxcue.detectors import Media, SceneDetector


def test_scene_cuts(cuts_video):
    events = SceneDetector().detect(Media(str(cuts_video), None, 6.0))
    times = [e.time for e in events]
    assert len(times) == 2
    assert abs(times[0] - 2.0) < 0.1 and abs(times[1] - 4.0) < 0.1
    assert all(e.kind == "scene_change" and e.source == "scenes" for e in events)
    assert all(0 < e.strength <= 1 for e in events)


def test_single_shot_no_cuts(bursts_video):
    assert SceneDetector().detect(Media(str(bursts_video), None, 6.0)) == []


def test_scene_detail(cuts_video):
    e = SceneDetector().detect(Media(str(cuts_video), None, 6.0))[0]
    assert "new shot" in e.detail
