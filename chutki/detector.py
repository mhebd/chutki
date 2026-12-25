"""Find sharp sounds and cut each one out for the classifier."""
from collections import deque
from dataclasses import dataclass

import numpy as np

from .audio import SAMPLE_RATE

FLOOR = 0.08          # quietest peak that can count as a clap or snap
NOISE_FACTOR = 8      # and it must stand this far above the background
NOISE_ALPHA = 0.02
MIN_GAP = 0.12
PRE = int(0.02 * SAMPLE_RATE)
POST = int(0.4 * SAMPLE_RATE)
WINDOW = 15600        # YAMNet input length
KEEP = SAMPLE_RATE    # audio history, longer than one segment


@dataclass
class Onset:
    t: float


@dataclass
class Segment:
    t: float
    samples: np.ndarray


class OnsetDetector:
    def __init__(self):
        self._audio = np.zeros(0, np.float32)
        self._start = 0               # sample number of self._audio[0]
        self._noise = 0.0
        self._peaks = deque(maxlen=3)
        self._pending = None          # sample number of the onset awaiting its segment
        self._last = None

    def feed(self, frame):
        pos = self._start + len(self._audio)
        self._audio = np.concatenate([self._audio, frame])
        peak = float(np.abs(frame).max())
        threshold = max(FLOOR, NOISE_FACTOR * self._noise)
        events = []
        if (peak >= threshold
                and len(self._peaks) == 3 and max(self._peaks) < threshold / 2
                and (self._last is None or pos - self._last >= MIN_GAP * SAMPLE_RATE)):
            if self._pending is not None:
                events.append(self._cut(min(pos - PRE, self._pending + POST)))
            self._pending = self._last = pos
            events.append(Onset(pos / SAMPLE_RATE))
        self._peaks.append(peak)
        rms = float(np.sqrt(np.mean(frame ** 2)))
        self._noise += NOISE_ALPHA * (rms - self._noise)

        end = pos + len(frame)
        if self._pending is not None and end >= self._pending + POST:
            events.append(self._cut(self._pending + POST))
        drop = len(self._audio) - KEEP
        if drop > 0:
            self._audio = self._audio[drop:]
            self._start += drop
        return events

    def _cut(self, end):
        begin = max(self._pending - PRE, self._start)
        part = self._audio[begin - self._start:end - self._start][:WINDOW]
        samples = np.zeros(WINDOW, np.float32)
        samples[:len(part)] = part
        t = self._pending / SAMPLE_RATE
        self._pending = None
        return Segment(t, samples)
