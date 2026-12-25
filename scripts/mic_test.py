"""Snap and clap at the microphone and see what Chutki hears. Ctrl+C to finish."""
import sys
from collections import Counter
from pathlib import Path

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from chutki.audio import frames  # noqa: E402
from chutki.classifier import Classifier  # noqa: E402
from chutki.detector import OnsetDetector, Segment  # noqa: E402

SENSITIVITY = 0.5


def main():
    classifier, detector, count = Classifier(ROOT / "models"), OnsetDetector(), Counter()
    print("Listening. Pause about a second between sounds. Ctrl+C when done.\n")
    try:
        for frame in frames():
            for event in detector.feed(frame):
                if isinstance(event, Segment):
                    snap, clap = classifier.scores(event.samples)
                    label = classifier.classify(event.samples, SENSITIVITY) or "-"
                    count[label] += 1
                    print(f"{event.t:7.1f}s  loudness {np.abs(event.samples).max():.2f}  snap {snap:.2f}  clap {clap:.2f}  -> {label}",
                          flush=True)
    except KeyboardInterrupt:
        pass
    print(f"\nTotals: snap {count['snap']}, clap {count['clap']}, ignored {count['-']}")


if __name__ == "__main__":
    main()
