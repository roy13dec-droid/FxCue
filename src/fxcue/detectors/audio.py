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
    the loudest frame), so pauses and room tone don't make ordinary speech look loud. Loud regions closer than ``merge_gap`` seconds are merged, and
    each region is reported once, at its start.
    """

    name = "loudness"
    needs = "audio"

    def __init__(self, threshold_db: float = 6.0, merge_gap: float = 0.5,
                 active_range_db: float = 30.0):
        self.threshold_db = threshold_db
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
        db = librosa.amplitude_to_db(np.maximum(rms, 1e-10), ref=1.0)
        active = db[db >= db.max() - self.active_range_db]
        median = float(np.median(active))
        excess = db - median
        loud = excess >= self.threshold_db
        if not loud.any():
            return []
        times = librosa.frames_to_time(np.arange(len(db)), sr=sr, hop_length=HOP)

        events: list[Event] = []
        start = peak = None
        last_t = -1e9
        for t, is_loud, ex in zip(times, loud, excess):
            if not is_loud:
                continue
            if start is not None and t - last_t <= self.merge_gap:
                peak = max(peak, ex)
            else:
                if start is not None:
                    events.append(self._event(start, peak))
                start, peak = t, ex
            last_t = t
        if start is not None:
            events.append(self._event(start, peak))
        return events

    def _event(self, t: float, excess_db: float) -> Event:
        # 6 dB over the median -> 0.25, 24 dB or more -> 1.0
        return Event(float(t), "loud_peak", excess_db / 24.0, self.name)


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

        _, beat_frames = librosa.beat.beat_track(onset_envelope=env, sr=sr, hop_length=HOP)
        events = [
            Event(float(librosa.frames_to_time(f, sr=sr, hop_length=HOP)), "beat",
                  float(norm[f]), self.name)
            for f in np.atleast_1d(beat_frames)
        ]
        onset_frames = librosa.onset.onset_detect(
            onset_envelope=env, sr=sr, hop_length=HOP, backtrack=False
        )
        events += [
            Event(float(librosa.frames_to_time(f, sr=sr, hop_length=HOP)), "onset",
                  float(norm[f]), self.name)
            for f in onset_frames
            if norm[f] >= self.onset_threshold
        ]
        return sorted(events, key=lambda e: e.time)
