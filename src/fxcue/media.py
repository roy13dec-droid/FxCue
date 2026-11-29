"""Reading video files through FFmpeg (system install, or the one bundled by imageio-ffmpeg)."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import numpy as np

INSTALL_HINT = (
    "fxcue needs FFmpeg to read video files. Install it (https://ffmpeg.org/download.html, "
    "'brew install ffmpeg', 'sudo apt install ffmpeg', 'winget install ffmpeg') "
    "or run 'pip install imageio-ffmpeg'."
)


class MediaError(Exception):
    """A video could not be read, or FFmpeg is unavailable."""


def _bundled_ffmpeg() -> str | None:
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def ffmpeg_path() -> str:
    """Path to an FFmpeg executable: the system one first, then imageio-ffmpeg's."""
    path = shutil.which("ffmpeg") or _bundled_ffmpeg()
    if not path:
        raise MediaError("FFmpeg was not found. " + INSTALL_HINT)
    return path


def _check_exists(path: str) -> None:
    if not Path(path).is_file():
        raise FileNotFoundError(f"Video file not found: {path}")


def _probe_text(path: str) -> str:
    """FFmpeg's stream description for the file (it prints this to stderr)."""
    _check_exists(path)
    proc = subprocess.run(
        [ffmpeg_path(), "-hide_banner", "-i", str(path)],
        capture_output=True,
        text=True,
        errors="replace",
    )
    return proc.stderr


def probe_duration(path: str) -> float:
    """Duration of the video in seconds."""
    text = _probe_text(path)
    if "Duration:" not in text:
        raise MediaError(f"Could not read video file: {path}")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", text)
    if m:
        return _hms(*m.groups())
    # Live/streamed files (e.g. browser recordings) have "Duration: N/A": decode to measure.
    proc = subprocess.run(
        [ffmpeg_path(), "-hide_banner", "-i", str(path), "-f", "null", "-"],
        capture_output=True, text=True, errors="replace",
    )
    times = re.findall(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not times:
        raise MediaError(f"Could not work out the length of video file: {path}")
    return _hms(*times[-1])


def _hms(h: str, m: str, s: str) -> float:
    return int(h) * 3600 + int(m) * 60 + float(s)


def has_audio(path: str) -> bool:
    return bool(re.search(r"Stream #\S+.*: Audio:", _probe_text(path)))


def load_audio(path: str, sr: int = 22050) -> tuple[np.ndarray, int] | None:
    """Decode the audio track to mono float32 at ``sr`` Hz. Returns None if there is no audio."""
    text = _probe_text(path)
    if "Duration:" not in text:
        raise MediaError(f"Could not read video file: {path}")
    if not re.search(r"Stream #\S+.*: Audio:", text):
        return None
    proc = subprocess.run(
        [ffmpeg_path(), "-v", "error", "-i", str(path), "-vn", "-ac", "1",
         "-ar", str(sr), "-f", "f32le", "-"],
        capture_output=True,
    )
    if proc.returncode != 0:
        msg = proc.stderr.decode(errors="replace").strip()
        raise MediaError(f"Could not decode audio from {path}: {msg}")
    return np.frombuffer(proc.stdout, dtype=np.float32).copy(), sr
