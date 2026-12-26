"""Nearest-neighbour matching against the user's own recorded sounds."""
from collections import Counter
from pathlib import Path

import numpy as np

from .features import features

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
    temp = path.with_suffix(".tmp")
    with open(temp, "wb") as f:
        np.savez(f, x=x, labels=np.array(labels))
    temp.replace(path)


def load(path=PATH):
    """Read the training file; ValueError if it cannot be used."""
    try:
        with np.load(path) as data:
            x, labels = data["x"], [str(s) for s in data["labels"]]
    except FileNotFoundError:
        raise
    except Exception as e:      # numpy and zipfile raise many different types
        raise ValueError(f"unreadable training file: {e}") from e
    size = len(features(np.zeros(15600, np.float32)))
    if (x.ndim != 2 or x.shape != (len(labels), size) or not np.isfinite(x).all()
            or min(labels.count("snap"), labels.count("clap")) < 2):
        raise ValueError("training file does not fit; train again")
    return x, labels
