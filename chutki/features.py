"""Numbers describing one short sound: its tone and how fast it dies away."""
import numpy as np

from .audio import SAMPLE_RATE

START = int(0.02 * SAMPLE_RATE)   # a segment begins this long before its onset
SPECTRUM = int(0.06 * SAMPLE_RATE)
STEP = int(0.005 * SAMPLE_RATE)
STEPS = 24                        # 120 ms of loudness envelope
EDGES = np.geomspace(150, 8000, 25)
RANGE_DB = 50


def _db(power):
    power = power / (power.max() + 1e-20)
    return np.maximum(10 * np.log10(power + 1e-20), -RANGE_DB) / RANGE_DB


def features(samples):
    head = samples[START // 2:START // 2 + SPECTRUM]
    power = np.abs(np.fft.rfft(head * np.hanning(len(head)), 1024)) ** 2
    freqs = np.fft.rfftfreq(1024, 1 / SAMPLE_RATE)
    bands = np.array([power[(freqs >= lo) & (freqs < hi)].mean()
                      for lo, hi in zip(EDGES[:-1], EDGES[1:])])
    tail = samples[START // 2:START // 2 + STEP * STEPS].reshape(STEPS, STEP)
    return np.concatenate([_db(bands), _db((tail ** 2).mean(axis=1))]).astype(np.float32)
