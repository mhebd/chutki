"""Nearest-neighbour matching against the user's own recorded sounds."""
from collections import Counter
from pathlib import Path

import numpy as np

PATH = Path.home() / ".config" / "chutki" / "training.npz"
NEIGHBOURS = 5


class Model:
    def __init__(self, x, labels):
        self._x = np.asarray(x)
        self._labels = list(labels)

    def distance(self, vector):
        """Distance to the closest recorded sound."""
        return float(np.linalg.norm(self._x - vector, axis=1).min())

    def predict(self, vector):
        distance = np.linalg.norm(self._x - vector, axis=1)
        nearest = np.argsort(distance)[:NEIGHBOURS]
        return Counter(self._labels[i] for i in nearest).most_common(1)[0][0]


def leave_one_out(x, labels):
    """Guess each sound from all the others."""
    return [Model(np.delete(x, i, axis=0), labels[:i] + labels[i + 1:]).predict(x[i])
            for i in range(len(labels))]


def save(path, x, labels):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(path, x=x, labels=np.array(labels))


def load(path=PATH):
    with np.load(path) as data:
        return data["x"], [str(s) for s in data["labels"]]
