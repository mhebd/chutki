import numpy as np
import pytest

from chutki.classifier import Classifier
from chutki.features import features
from chutki.model import save

from test_model import burst


@pytest.fixture
def classifier(tmp_path):
    labels = ["snap"] * 8 + ["clap"] * 8
    save(tmp_path / "t.npz", [features(burst(k, i)) for i, k in enumerate(labels)], labels)
    return Classifier(tmp_path / "t.npz")


def test_recognises_trained_sounds(classifier):
    assert classifier.classify(burst("snap", 100), 0.5) == "snap"
    assert classifier.classify(burst("clap", 101), 0.5) == "clap"


def test_unfamiliar_sound_is_nothing(classifier):
    tone = (0.3 * np.sin(2 * np.pi * 300 * np.arange(15600) / 16000)).astype(np.float32)
    assert classifier.classify(tone, 1.0) is None


def test_without_training_it_says_so(tmp_path):
    with pytest.raises(FileNotFoundError):
        Classifier(tmp_path / "none.npz")
