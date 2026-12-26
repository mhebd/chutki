import numpy as np

from chutki.features import features
from chutki.model import Model, leave_one_out, load, save


def burst(kind, seed, amp=0.3):  # "snap": bright and short, "clap": dull and longer
    rng = np.random.default_rng(seed)
    x = rng.uniform(-1, 1, 6400)
    if kind == "snap":
        x, decay = np.diff(x, prepend=0) / 2, 0.01
    else:
        x, decay = np.convolve(x, np.ones(8) / 8, "same") * 2, 0.04
    y = np.zeros(15600, np.float32)
    y[320:6720] = amp * x * np.exp(-np.arange(6400) / 16000 / decay)
    return y


def training():
    labels = ["snap"] * 8 + ["clap"] * 8
    return np.array([features(burst(k, i)) for i, k in enumerate(labels)]), labels


def test_features_do_not_depend_on_loudness():
    np.testing.assert_allclose(features(burst("clap", 1, 0.1)),
                               features(burst("clap", 1, 0.6)), atol=1e-3)


def test_silence_has_finite_features():
    assert np.isfinite(features(np.zeros(15600, np.float32))).all()


def test_learns_to_tell_snaps_from_claps():
    model = Model(*training())
    assert model.predict(features(burst("snap", 100))) == "snap"
    assert model.predict(features(burst("clap", 101))) == "clap"


def test_leave_one_out_gives_one_guess_per_sound():
    x, labels = training()
    assert leave_one_out(x, labels) == labels


def test_save_and_load(tmp_path):
    x, labels = training()
    save(tmp_path / "a" / "t.npz", x, labels)
    x2, labels2 = load(tmp_path / "a" / "t.npz")
    np.testing.assert_allclose(x, x2)
    assert labels2 == labels
