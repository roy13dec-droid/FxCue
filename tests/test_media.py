import pytest

from fxcue import MediaError
from fxcue import media


def test_missing_file_raises(tmp_path):
    missing = tmp_path / "nope.mp4"
    with pytest.raises(FileNotFoundError, match="nope.mp4"):
        media.load_audio(str(missing))
    with pytest.raises(FileNotFoundError, match="nope.mp4"):
        media.probe_duration(str(missing))


def test_unreadable_file_raises_media_error(tmp_path):
    bad = tmp_path / "bad.mp4"
    bad.write_bytes(b"not a video at all")
    with pytest.raises(MediaError, match="bad.mp4"):
        media.probe_duration(str(bad))


def test_no_audio_returns_none(noaudio_video):
    assert media.load_audio(str(noaudio_video)) is None


def test_load_audio_length(bursts_video):
    y, sr = media.load_audio(str(bursts_video))
    assert sr == 22050
    assert y.ndim == 1 and y.dtype.name == "float32"
    assert abs(len(y) / sr - 6.0) < 0.1


def test_probe_duration(cuts_video):
    assert abs(media.probe_duration(str(cuts_video)) - 6.0) < 0.1


def test_ffmpeg_missing_message(monkeypatch):
    monkeypatch.setattr(media.shutil, "which", lambda name: None)
    monkeypatch.setattr(media, "_bundled_ffmpeg", lambda: None)
    with pytest.raises(MediaError, match="FFmpeg"):
        media.ffmpeg_path()


def test_duration_without_header(live_webm):
    assert "N/A" in media._probe_text(str(live_webm))  # the fixture really lacks a duration
    assert abs(media.probe_duration(str(live_webm)) - 3.0) < 0.15
