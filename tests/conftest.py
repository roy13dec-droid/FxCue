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


def _pauses(media_dir, name, shout):
    """10 s 'speech with pauses': faint room noise, three 0.6 s phrases at 1, 4 and 7 s.
    With shout=True a much louder 0.3 s shout is added at 8.5 s."""
    out = media_dir / name
    expr = ("0.002*random(0)"
            "+0.1*sin(2*PI*300*t)*(between(t,1,1.6)+between(t,4,4.6)+between(t,7,7.6))")
    if shout:
        expr += "+0.9*sin(2*PI*500*t)*between(t,8.5,8.8)"
    _ff(
        "-f", "lavfi", "-i", "color=gray:s=160x90:d=10:r=25",
        "-f", "lavfi", "-i", f"aevalsrc='{expr}':s=22050:d=10",
        "-t", "10", *VIDEO, "-c:a", "aac", str(out),
    )
    return out


@pytest.fixture(scope="session")
def pauses_video(media_dir):
    return _pauses(media_dir, "pauses.mp4", shout=False)


@pytest.fixture(scope="session")
def pauses_shout_video(media_dir):
    return _pauses(media_dir, "pauses_shout.mp4", shout=True)


@pytest.fixture(scope="session")
def live_webm(media_dir):
    """3 s live-mode WebM (like a browser MediaRecorder file): its header has no duration."""
    out = media_dir / "live.webm"
    with open(out, "wb") as fh:
        subprocess.run(
            [ffmpeg_path(), "-loglevel", "error",
             "-f", "lavfi", "-i", "color=red:s=160x90:d=3:r=25",
             "-f", "lavfi", "-i", "sine=f=220:r=22050:d=3",
             "-t", "3", "-c:v", "libvpx", "-c:a", "libopus", "-f", "webm", "-live", "1", "pipe:1"],
            stdout=fh, check=True,
        )
    return out


@pytest.fixture(scope="session")
def music_hits_video(media_dir):
    """12 s 'music': kick drum every 0.5 s over a soft pad, with two big hits at 4.0 s and 9.0 s."""
    out = media_dir / "music_hits.mp4"
    expr = ("0.5*sin(2*PI*60*t)*exp(-mod(t,0.5)*30)"
            "+0.08*sin(2*PI*110*t)"
            "+0.9*sin(2*PI*45*t)*exp(-(t-4)*4)*between(t,4,5)"
            "+0.9*sin(2*PI*45*t)*exp(-(t-9)*4)*between(t,9,10)")
    _ff(
        "-f", "lavfi", "-i", "color=gray:s=160x90:d=12:r=25",
        "-f", "lavfi", "-i", f"aevalsrc='{expr}':s=22050:d=12",
        "-t", "12", *VIDEO, "-c:a", "aac", str(out),
    )
    return out
