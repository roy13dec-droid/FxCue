import numpy as np

from fxcue.detectors import BeatDetector, LoudnessDetector, Media
from fxcue.media import load_audio


def _media(path, duration):
    return Media(str(path), load_audio(str(path)), duration)


def test_loudness_finds_bursts(bursts_video):
    events = LoudnessDetector().detect(_media(bursts_video, 6.0))
    times = [e.time for e in events]
    assert len(times) == 2
    assert abs(times[0] - 1.5) < 0.15 and abs(times[1] - 4.5) < 0.15
    assert all(e.kind == "loud_peak" and e.source == "loudness" for e in events)
    assert all(0 < e.strength <= 1 for e in events)


def test_loudness_silent_is_empty(cuts_video):
    assert LoudnessDetector().detect(_media(cuts_video, 6.0)) == []


def test_loudness_constant_tone_is_empty():
    sr = 22050
    t = np.arange(sr * 5) / sr
    y = (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    assert LoudnessDetector().detect(Media("tone", (y, sr), 5.0)) == []


def test_beats_tempo(clicks_video):
    events = BeatDetector().detect(_media(clicks_video, 8.0))
    beats = [e.time for e in events if e.kind == "beat"]
    assert len(beats) >= 12
    assert abs(float(np.median(np.diff(beats))) - 0.5) < 0.05


def test_beats_silent_is_empty(cuts_video):
    assert BeatDetector().detect(_media(cuts_video, 6.0)) == []


def test_detectors_no_audio():
    m = Media("x.mp4", None, 3.0)
    assert LoudnessDetector().detect(m) == []
    assert BeatDetector().detect(m) == []


def test_beats_short_clip_is_empty(short_video):
    assert BeatDetector().detect(_media(short_video, 0.5)) == []


def test_loudness_speech_pauses_no_spam(pauses_video):
    assert LoudnessDetector().detect(_media(pauses_video, 10.0)) == []


def test_loudness_speech_pauses_finds_shout(pauses_shout_video):
    events = LoudnessDetector().detect(_media(pauses_shout_video, 10.0))
    assert len(events) == 1 and abs(events[0].time - 8.5) < 0.15


def test_loudness_music_finds_only_big_hits(music_hits_video):
    """Routine drum kicks are not 'loud moments'; the two big hits are."""
    events = LoudnessDetector().detect(_media(music_hits_video, 12.0))
    times = [e.time for e in events]
    assert len(times) == 2, times
    assert abs(times[0] - 4.0) < 0.2 and abs(times[1] - 9.0) < 0.2
