"""Tiny synthetic videos with known cut/burst/beat times, generated with FFmpeg."""

import subprocess

import pytest

from fxcue.media import ffmpeg_path


def _ff(*args):
    subprocess.run([ffmpeg_path(), "-y", "-loglevel", "error", *args], check=True)


VIDEO = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "25"]


@pytest.fixture(scope="session")
def media_dir(tmp_path_factory):
    return tmp_path_factory.mktemp("media")


@pytest.fixture(scope="session")
def cuts_video(media_dir):
    """6 s: red -> green at 2.0 s -> blue at 4.0 s, with silent audio."""
    out = media_dir / "cuts.mp4"
    _ff(
        "-f", "lavfi", "-i", "color=red:s=160x90:d=2:r=25",
        "-f", "lavfi", "-i", "color=green:s=160x90:d=2:r=25",
        "-f", "lavfi", "-i", "color=blue:s=160x90:d=2:r=25",
        "-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono",
        "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
        "-map", "[v]", "-map", "3:a", "-t", "6", *VIDEO, "-c:a", "aac", str(out),
    )
    return out


@pytest.fixture(scope="session")
def bursts_video(media_dir):
    """6 s single colour; quiet 220 Hz tone with loud bursts at 1.5 s and 4.5 s (0.3 s long)."""
    out = media_dir / "bursts.mp4"
    expr = "0.03*sin(2*PI*220*t)+0.8*sin(2*PI*440*t)*(between(t,1.5,1.8)+between(t,4.5,4.8))"
    _ff(
        "-f", "lavfi", "-i", "color=gray:s=160x90:d=6:r=25",
        "-f", "lavfi", "-i", f"aevalsrc='{expr}':s=22050:d=6",
        "-t", "6", *VIDEO, "-c:a", "aac", str(out),
    )
    return out


@pytest.fixture(scope="session")
def clicks_video(media_dir):
    """8 s with a click every 0.5 s (120 BPM)."""
    out = media_dir / "clicks.mp4"
    expr = "0.9*sin(2*PI*1000*t)*lt(mod(t,0.5),0.03)"
    _ff(
        "-f", "lavfi", "-i", "color=black:s=160x90:d=8:r=25",
        "-f", "lavfi", "-i", f"aevalsrc='{expr}':s=22050:d=8",
        "-t", "8", *VIDEO, "-c:a", "aac", str(out),
    )
    return out


@pytest.fixture(scope="session")
def noaudio_video(media_dir):
    """3 s, two colours (cut at 1.5 s), no audio stream."""
    out = media_dir / "noaudio.mp4"
    _ff(
        "-f", "lavfi", "-i", "color=red:s=160x90:d=1.5:r=25",
        "-f", "lavfi", "-i", "color=white:s=160x90:d=1.5:r=25",
        "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
        "-map", "[v]", *VIDEO, str(out),
    )
    return out


@pytest.fixture(scope="session")
def short_video(media_dir):
    """0.5 s, one colour, quiet tone."""
    out = media_dir / "short.mp4"
    _ff(
        "-f", "lavfi", "-i", "color=gray:s=160x90:d=0.5:r=25",
        "-f", "lavfi", "-i", "sine=f=220:r=22050:d=0.5",
        "-t", "0.5", *VIDEO, "-c:a", "aac", str(out),
    )
    return out
