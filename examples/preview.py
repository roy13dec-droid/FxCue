"""Render a rough preview of an fxcue plan, so you can see (and hear) what it suggests.

    python examples/preview.py input.mp4 preview.mp4 [--style energetic] [--side-by-side]

This is an illustration, not part of the library: real apps apply cues with their own
effects. It needs only what fxcue already installs (OpenCV, numpy) plus FFmpeg.
"""

from __future__ import annotations

import argparse
import math
import subprocess
import tempfile
import wave
from pathlib import Path

import cv2
import numpy as np

import fxcue
from fxcue.media import ffmpeg_path, load_audio

LABEL_SECONDS = 1.0
SR = 44100


# ---------------------------------------------------------------- visual effects

def _zoom(img, scale):
    if scale <= 1.001:
        return img
    h, w = img.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), 0, scale)
    return cv2.warpAffine(img, m, (w, h), borderMode=cv2.BORDER_REFLECT)


def _shift_blur(img, dx, blur):
    h, w = img.shape[:2]
    out = cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, 0]]), (w, h),
                         borderMode=cv2.BORDER_REFLECT)
    if blur > 1:
        k = np.zeros((1, blur), np.float32)
        k[0, :] = 1.0 / blur
        out = cv2.filter2D(out, -1, k)
    return out


def apply_visuals(img, t, cues, w):
    scale, dx, dy, flash = 1.0, 0.0, 0.0, 0.0
    whip = None
    for c in cues:
        d = t - c.time
        if c.effect == "zoom_in" and -0.05 <= d <= 0.9:
            # ease in over 0.2 s, hold, ease out by 0.9 s
            k = min(1.0, max(0.0, d / 0.2)) if d < 0.5 else max(0.0, 1 - (d - 0.5) / 0.4)
            scale *= 1 + 0.18 * (0.5 - 0.5 * math.cos(math.pi * k))
        elif c.effect == "punch_zoom" and 0 <= d <= 0.5:
            scale *= 1 + 0.28 * math.exp(-d / 0.12)
        elif c.effect == "shake" and 0 <= d <= 0.4:
            a = 16 * math.exp(-d / 0.12)
            dx += a * math.sin(d * 90)
            dy += a * math.cos(d * 70)
        elif c.effect == "flash" and 0 <= d <= 0.25:
            flash = max(flash, 0.75 * math.exp(-d / 0.06))
        elif c.effect == "transition" and abs(d) <= 0.22:
            whip = 1 - abs(d) / 0.22  # 0..1, peaks at the cut
            whip_dir = -1 if d < 0 else 1
    out = _zoom(img, scale)
    if dx or dy:
        h = out.shape[0]
        out = cv2.warpAffine(out, np.float32([[1, 0, dx], [0, 1, dy]]), (w, h),
                             borderMode=cv2.BORDER_REFLECT)
    if whip is not None:
        out = _shift_blur(out, whip_dir * whip * w * 0.25, int(whip * 70))
    if flash > 0:
        out = cv2.addWeighted(out, 1 - flash, np.full_like(out, 255), flash, 0)
    return out


def draw_labels(img, t, cues):
    shown = [c for c in cues if 0 <= t - c.time <= LABEL_SECONDS]
    y = 16
    for c in shown:
        text = f"{c.effect.replace('_', ' ').upper()}  -  {c.reason}"
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
        cv2.rectangle(img, (12, y), (12 + tw + 16, y + th + 14), (20, 20, 20), -1)
        cv2.putText(img, text, (20, y + th + 6), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    (80, 230, 255) if c.is_visual else (180, 255, 160), 1, cv2.LINE_AA)
        y += th + 22
    return img


def header(img, text):
    cv2.rectangle(img, (0, img.shape[0] - 34), (img.shape[1], img.shape[0]), (0, 0, 0), -1)
    cv2.putText(img, text, (14, img.shape[0] - 11), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (255, 255, 255), 1, cv2.LINE_AA)
    return img


# ---------------------------------------------------------------- sound effects

def sfx_track(cues, n):
    rng = np.random.default_rng(0)
    out = np.zeros(n, np.float32)
    for c in cues:
        if c.effect == "whoosh_sfx":
            length = int(0.6 * SR)
            start = int((c.time - 0.35) * SR)
            noise = rng.standard_normal(length).astype(np.float32)
            # rising then falling band of noise: a simple 'whoosh'
            env = np.sin(np.linspace(0, math.pi, length)) ** 2
            smooth = np.convolve(noise, np.ones(12) / 12, mode="same")
            snd = 0.5 * smooth * env
        elif c.effect == "impact_sfx":
            length = int(0.5 * SR)
            start = int(c.time * SR)
            tt = np.arange(length) / SR
            snd = (0.9 * np.sin(2 * math.pi * 50 * tt) * np.exp(-tt / 0.12)
                   + 0.3 * rng.standard_normal(length) * np.exp(-tt / 0.02)).astype(np.float32)
        else:
            continue
        a, b = max(0, start), min(n, start + len(snd))
        if a < b:
            out[a:b] += snd[a - start:b - start]
    return out


def write_wav(path, samples):
    samples = np.clip(samples, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((samples * 32767).astype(np.int16).tobytes())


# ---------------------------------------------------------------- main

def render(src, dst, style="energetic", side_by_side=False):
    plan = fxcue.plan(src, style=style)
    cap = cv2.VideoCapture(str(src))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out_w = w * 2 if side_by_side else w

    with tempfile.TemporaryDirectory() as tmp:
        silent = Path(tmp) / "video.mp4"
        writer = cv2.VideoWriter(str(silent), cv2.VideoWriter_fourcc(*"mp4v"), fps, (out_w, h))
        i = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            t = i / fps
            after = draw_labels(apply_visuals(frame, t, plan.cues, w), t, plan.cues)
            if side_by_side:
                before = header(frame.copy(), "BEFORE")
                after = header(after, f"AFTER  -  fxcue ({plan.style})")
                after = np.hstack([before, after])
            writer.write(after)
            i += 1
        writer.release()
        cap.release()

        audio = load_audio(str(src), sr=SR)
        n = int(round(i / fps * SR))
        base = np.zeros(n, np.float32)
        if audio is not None:
            y = audio[0][:n]
            base[:len(y)] = y
        wav = Path(tmp) / "audio.wav"
        write_wav(wav, base + sfx_track(plan.cues, n))
        subprocess.run([ffmpeg_path(), "-y", "-loglevel", "error", "-i", str(silent), "-i", str(wav),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                        "-c:a", "aac", "-b:a", "160k", "-shortest", str(dst)], check=True)
    return plan


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--style", default="energetic", choices=list(fxcue.STYLES))
    p.add_argument("--side-by-side", action="store_true", help="show the original next to the preview")
    a = p.parse_args()
    plan = render(a.input, a.output, a.style, a.side_by_side)
    print(f"Wrote {a.output} with {len(plan.cues)} cues")


if __name__ == "__main__":
    main()
