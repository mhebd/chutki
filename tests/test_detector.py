import numpy as np

from chutki.detector import Onset, OnsetDetector, Segment


def click(at_s, total_s=2.0, amp=0.6):  # silence with 10 ms noise bursts
    x = np.zeros(int(total_s * 16000), np.float32)
    for t in at_s:
        i = int(t * 16000)
        x[i:i + 160] = amp * np.random.default_rng(0).uniform(-1, 1, 160)
    return x


def run(x):
    d = OnsetDetector()
    return [e for i in range(0, len(x), 160) for e in d.feed(x[i:i + 160])]


def test_one_click_gives_one_onset_and_one_segment():
    ev = run(click([0.5]))
    assert [type(e) for e in ev] == [Onset, Segment]
    assert abs(ev[0].t - 0.5) < 0.03
    assert len(ev[1].samples) == 15600


def test_two_clicks_300ms_apart_are_two_onsets():
    ev = run(click([0.5, 0.8]))
    assert sum(isinstance(e, Onset) for e in ev) == 2
    first = next(e for e in ev if isinstance(e, Segment))
    assert np.abs(first.samples[int(0.2 * 16000):]).max() == 0  # second clap not inside


def test_silence_and_steady_noise_give_nothing():
    assert run(np.zeros(32000, np.float32)) == []
    steady = np.random.default_rng(1).uniform(-0.3, 0.3, 80000).astype(np.float32)
    assert [e for e in run(steady) if e.t > 1.0] == []
