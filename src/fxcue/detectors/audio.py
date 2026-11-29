"""Audio detectors: sudden loud moments and music beats (librosa)."""

from __future__ import annotations

import numpy as np

from ..models import Event

HOP = 512
SILENCE_RMS = 1e-4  # below this the whole clip is treated as silent


def _is_silent(y: np.ndarray) -> bool:
    return y.size == 0 or float(np.sqrt(np.mean(y.astype(np.float64) ** 2))) < SILENCE_RMS


class LoudnessDetector:
    """Finds moments much louder than the clip's own typical level.

    A frame counts as loud when its RMS level is at least ``threshold_db`` above the
    clip's typical level: the median of its *active* frames (within ``active_range_db`` of
    the loudest frame), so pauses and room tone don't make ordinary speech look loud.
    Levels are averaged over ``smooth`` seconds first, so short routine transients such as
    drum kicks don't count (those are the beat detector's job); sustained loud moments do. Loud regions closer than ``merge_gap`` seconds are merged, and
    each region is reported once, at its start.
    """

    name = "loudness"
    needs = "audio"

    def __init__(self, threshold_db: float = 6.0, merge_gap: float = 0.5,
                 active_range_db: float = 30.0, smooth: float = 0.25):
        self.threshold_db = threshold_db
        self.smooth = smooth
        self.active_range_db = active_range_db
        self.merge_gap = merge_gap

    def detect(self, media) -> list[Event]:
        if media.audio is None:
            return []
        y, sr = media.audio
        if _is_silent(y):
            return []
        import librosa

        rms = librosa.feature.rms(y=y, hop_length=HOP)[0]
        raw_db = librosa.amplitude_to_db(np.maximum(rms, 1e-10), ref=1.0)
        width = max(1, int(round(self.smooth * sr / HOP)))
        if width > 1:
            power = np.convolve(rms ** 2, np.ones(width) / width, mode="same")
            db = librosa.amplitude_to_db(np.maximum(np.sqrt(power), 1e-10), ref=1.0)
        else:
            db = raw_db
        active = db[db >= db.max() - self.active_range_db]
        median = float(np.median(active))
        excess = db - median
        loud = np.flatnonzero(excess >= self.threshold_db)
        if loud.size == 0:
            return []
        times = librosa.frames_to_time(np.arange(len(db)), sr=sr, hop_length=HOP)
        gap_frames = max(1, int(round(self.merge_gap * sr / HOP)))

        # Group loud frames into regions (frames closer than merge_gap belong together).
        regions: list[list[int]] = [[loud[0], loud[0]]]
        for i in loud[1:]:
            if i - regions[-1][1] <= gap_frames:
                regions[-1][1] = i
            else:
                regions.append([i, i])

        events: list[Event] = []
        for start, end in regions:
            # Smoothing spreads a region earlier; report where the actual sound gets loud.
            span = np.arange(start, end + 1)
            crossing = span[raw_db[span] - median >= self.threshold_db]
            onset = int(crossing[0]) if crossing.size else int(start)
            events.append(self._event(float(times[onset]), float(excess[span].max())))
        return events

    def _event(self, t: float, excess_db: float) -> Event:
        # 6 dB over the median -> 0.25, 24 dB or more -> 1.0
        db = round(excess_db)
        ear = 2 ** (db / 10)  # ~10 dB sounds about twice as loud
        detail = (f"About {db} dB louder than the rest of the clip, "
                  f"roughly {ear:.1f}x as loud to the ear")
        return Event(float(t), "loud_peak", excess_db / 24.0, self.name, detail)


class BeatDetector:
    """Music beats (``kind="beat"``) and strong hits (``kind="onset"``)."""

    name = "beats"
    needs = "audio"

    def __init__(self, onset_threshold: float = 0.6, min_seconds: float = 2.0):
        self.onset_threshold = onset_threshold
        self.min_seconds = min_seconds  # beat tracking is meaningless on very short clips

    def detect(self, media) -> list[Event]:
        if media.audio is None:
            return []
        y, sr = media.audio
        if _is_silent(y) or len(y) < self.min_seconds * sr:
            return []
        import librosa

        env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=HOP)
        top = float(env.max())
        if top <= 0:
            return []
        norm = env / top

        tempo, beat_frames = librosa.beat.beat_track(onset_envelope=env, sr=sr, hop_length=HOP)
        bpm = int(round(float(np.atleast_1d(tempo)[0])))
        events = [
            Event(float(librosa.frames_to_time(f, sr=sr, hop_length=HOP)), "beat",
                  float(norm[f]), self.name, f"On the beat of the music (about {bpm} BPM)")
            for f in np.atleast_1d(beat_frames)
        ]
        onset_frames = librosa.onset.onset_detect(
            onset_envelope=env, sr=sr, hop_length=HOP, backtrack=False
        )
        events += [
            Event(float(librosa.frames_to_time(f, sr=sr, hop_length=HOP)), "onset",
                  float(norm[f]), self.name,
                  f"A sharp hit in the sound, {norm[f] * 100:.0f}% as strong as the hardest hit in the clip")
            for f in onset_frames
            if norm[f] >= self.onset_threshold
        ]
        return sorted(events, key=lambda e: e.time)
