"""Label a short sound as the user's snap, their clap, or neither."""
import numpy as np

from . import model
from .features import features


class Classifier:
    def __init__(self, path=model.PATH):
        x, labels = model.load(path)
        self._model = model.Model(x, labels)
        # How far apart the user's own snaps and claps are from each other.
        keep = [i for i, label in enumerate(labels) if label != "other"]
        x, labels = x[keep], [labels[i] for i in keep]
        self._spread = float(np.percentile(
            [model.Model(np.delete(x, i, axis=0), labels[:i] + labels[i + 1:]).distance(x[i])
             for i in range(len(labels))], 95))

    def match(self, samples):
        """Return (label, distance relative to the training spread)."""
        vector = features(samples)
        return (self._model.predict(vector),
                self._model.distance(vector) / max(self._spread, 1e-6))

    def classify(self, samples, sensitivity):
        label, far = self.match(samples)
        if label == "other" or far > 1 + 2 * sensitivity:
            return None
        return label
