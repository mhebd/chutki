"""Label a short sound as a finger snap, a clap or neither, using YAMNet."""
import csv
from pathlib import Path

import numpy as np
from ai_edge_litert.interpreter import Interpreter


def decide(snap, clap, sensitivity):
    threshold = 0.5 - 0.4 * sensitivity
    score, label = max((snap, "snap"), (clap, "clap"))
    return label if score >= threshold - 1e-9 else None


class Classifier:
    def __init__(self, model_dir):
        model_dir = Path(model_dir)
        with open(model_dir / "yamnet_class_map.csv", newline="") as f:
            index = {row["display_name"]: int(row["index"]) for row in csv.DictReader(f)}
        self._snap = index["Finger snapping"]
        self._clap = index["Clapping"]
        self._model = Interpreter(model_path=str(model_dir / "yamnet.tflite"))
        self._model.allocate_tensors()
        self._in = self._model.get_input_details()[0]["index"]
        self._out = self._model.get_output_details()[0]["index"]

    def scores(self, samples):
        """Return (snap, clap) scores for 15600 samples."""
        self._model.set_tensor(self._in, np.asarray(samples, np.float32))
        self._model.invoke()
        out = self._model.get_tensor(self._out)[0]
        return float(out[self._snap]), float(out[self._clap])

    def classify(self, samples, sensitivity):
        return decide(*self.scores(samples), sensitivity)
