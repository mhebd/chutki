"""Collect the user's snaps and claps and turn them into training."""
import numpy as np

from . import audio, model
from .detector import OnsetDetector, Segment
from .features import features

# (label, instruction, sounds wanted, seconds)
STEPS = (("snap", "Snap your fingers 20 times, about a second apart.", 20, None),
         ("clap", "Clap 20 times, about a second apart.", 20, None),
         ("other", "For 60 seconds type and talk. Do not snap or clap.", None, 60))
SKIP_S = 1.0    # the click or key press that started the step
GOOD = 0.8      # share of each sound that must be told apart


def collect(count=None, seconds=None, frames=audio.frames, on_heard=None, cancel=None):
    """Return the features of the sounds heard, or None if cancelled."""
    detector, found, fed = OnsetDetector(), [], 0
    source = frames()
    try:
        for frame in source:
            if cancel is not None and cancel.is_set():
                return None
            fed += len(frame)
            for event in detector.feed(frame):
                if isinstance(event, Segment) and event.t >= SKIP_S:
                    found.append(features(event.samples))
                    if on_heard:
                        on_heard(len(found))
                    if count and len(found) >= count:
                        return found
            if seconds and fed >= seconds * audio.SAMPLE_RATE:
                return found
        raise audio.MicError("recorder stopped")
    finally:
        source.close()


class Session:
    def __init__(self):
        self._index = 0
        self._x, self._labels = [], []

    @property
    def done(self):
        return self._index >= len(STEPS)

    @property
    def step(self):
        return STEPS[self._index]

    @property
    def number(self):
        return self._index + 1

    def add(self, found):
        self._x += found
        self._labels += [self.step[0]] * len(found)
        self._index += 1

    def score(self):
        """{label: (told apart, recorded)} for snaps and claps."""
        guesses = (model.leave_one_out(self._x_array(), self._labels)
                   if len(self._labels) > 1 else [None] * len(self._labels))
        return {label: (sum(g == l == label for g, l in zip(guesses, self._labels)),
                        self._labels.count(label)) for label in ("snap", "clap")}

    def usable(self):
        return min(self._labels.count("snap"), self._labels.count("clap")) >= 2

    def good(self):
        return all(total >= STEPS[0][2] and right >= GOOD * total
                   for right, total in self.score().values())

    def save(self, path=model.PATH):
        if not self.usable():
            raise ValueError("not enough snaps and claps")
        model.save(path, self._x_array(), self._labels)

    def _x_array(self):
        return np.array(self._x)
