"""Make the 16 s demo video used in the README: 4 scenes, a 120 BPM beat and two big hits.

    python examples/make_demo_video.py demo_source.mp4
    python examples/preview.py demo_source.mp4 demo.mp4 --side-by-side
"""
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

from fxcue.media import ffmpeg_path

OUT = sys.argv[1] if len(sys.argv) > 1 else "demo_source.mp4"
WAV = str(Path(tempfile.mkdtemp()) / "music.wav")

SR = 44100
DUR = 16.0
t = np.arange(int(SR * DUR)) / SR
audio = np.zeros_like(t)

def env(start, length, decay):
    e = np.zeros_like(t)
    m = (t >= start) & (t < start + length)
    e[m] = np.exp(-(t[m] - start) / decay)
    return e

rng = np.random.default_rng(7)
# kick every 0.5 s, hat on off-beats
for b in np.arange(0, DUR, 0.5):
    e = env(b, 0.25, 0.05)
    audio += 0.35 * e * np.sin(2 * np.pi * (55 + 90 * np.exp(-(t - b).clip(0) / 0.02)) * (t - b))
    h = env(b + 0.25, 0.05, 0.01)
    audio += 0.06 * h * rng.standard_normal(len(t))
# soft bass/pad bed that changes chord each scene
for i, f in enumerate([110, 98, 131, 87]):
    m = (t >= i * 4) & (t < (i + 1) * 4)
    audio[m] += 0.06 * np.sin(2 * np.pi * f * t[m]) + 0.03 * np.sin(2 * np.pi * f * 1.5 * t[m])
# two big hits (the "loud moments")
for hit, amp in ((2.0, 0.9), (10.0, 3.0)):
    e = env(hit, 1.0, 0.25)
    audio += amp * e * (np.sin(2 * np.pi * 45 * (t - hit)) + 0.4 * rng.standard_normal(len(t)) * env(hit, 0.15, 0.04))

audio = np.clip(audio / np.abs(audio).max() * 0.9, -1, 1)
with wave.open(WAV, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((audio * 32767).astype(np.int16).tobytes())

S = "640x360"
scenes = [
    f"mandelbrot=s={S}:r=25:start_x=-0.743643887037151:start_y=0.13182590420533:start_scale=0.3:end_scale=0.02:end_pts=100,trim=duration=4",
    f"cellauto=s=320x180:rule=110:rate=25:random_fill_ratio=0.5,scale=640:360:flags=neighbor,lutrgb=r=val*0.95:g=val*0.35:b=val*0.75,trim=duration=4",
    f"cellauto=s=320x180:rule=90:rate=25:pattern=1,scale=640:360:flags=neighbor,lutrgb=r=val*0.3:g=val*0.95:b=val*0.85,trim=duration=4",
    f"mandelbrot=s={S}:r=25:start_x=-1.25066:start_y=0.02012:start_scale=0.2:end_scale=0.01:end_pts=100:inner=convergence,trim=duration=4",
]
inputs = []
for s in scenes:
    inputs += ["-f", "lavfi", "-i", s]
filt = "".join(f"[{i}:v]format=yuv420p,setsar=1[v{i}];" for i in range(4))
filt += "[v0][v1][v2][v3]concat=n=4:v=1:a=0[v]"
subprocess.run([ffmpeg_path(), "-y", "-loglevel", "error", *inputs, "-i", WAV,
                "-filter_complex", filt, "-map", "[v]", "-map", "4:a", "-t", "16",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                OUT], check=True)
print(f"Wrote {OUT}")
