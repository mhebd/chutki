from pathlib import Path

import numpy as np
import pytest

from chutki.classifier import Classifier, decide

MODELS = Path(__file__).parent.parent / "models"


@pytest.mark.parametrize("snap,clap,sens,want", [
    (0.8, 0.1, 0.5, "snap"),
    (0.1, 0.8, 0.5, "clap"),
    (0.2, 0.2, 0.5, None),    # threshold 0.30
    (0.2, 0.0, 1.0, "snap"),  # threshold 0.10
    (0.4, 0.0, 0.0, None),    # threshold 0.50
])
def test_decide(snap, clap, sens, want):
    assert decide(snap, clap, sens) == want


def test_silence_is_nothing():
    assert Classifier(MODELS).classify(np.zeros(15600, np.float32), 1.0) is None
