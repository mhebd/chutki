import threading

import numpy as np
import pytest

from chutki.audio import MicError
from chutki.model import load
from chutki.trainer import STEPS, Session, collect

from test_model import burst


def stream(times, total_s):
    x = np.zeros(int(total_s * 16000), np.float32)
    for t in times:
        i = int(t * 16000)
        x[i:i + 6400] = burst("clap", 0)[320:6720]
    return lambda: (x[i:i + 160] for i in range(0, len(x), 160))


def test_collect_stops_at_the_wanted_count_and_skips_the_first_second():
    heard = []
    found = collect(count=2, frames=stream([0.3, 1.5, 2.5, 3.5], 5), on_heard=heard.append)
    assert len(found) == 2 and heard == [1, 2]


def test_collect_stops_after_the_time_even_with_no_sounds():
    assert collect(seconds=2, frames=stream([], 5)) == []


def test_cancelled_collect_returns_none():
    cancel = threading.Event()
    cancel.set()
    assert collect(count=2, frames=stream([1.5], 3), cancel=cancel) is None


def test_recorder_ending_early_is_a_mic_error():
    with pytest.raises(MicError):
        collect(count=2, frames=stream([1.5], 3))


def filled(snap_kind="snap"):
    from chutki.features import features
    s = Session()
    s.add([features(burst(snap_kind, i)) for i in range(20)])
    s.add([features(burst("clap", 100 + i)) for i in range(20)])
    s.add([])
    return s


def test_session_walks_the_three_steps():
    s = Session()
    assert [s.step[0] for _ in STEPS[:1]] == ["snap"] and not s.done
    assert filled().done


def test_distinct_sounds_score_well_and_save(tmp_path):
    s = filled()
    assert s.score() == {"snap": (20, 20), "clap": (20, 20)} and s.good()
    s.save(tmp_path / "t.npz")
    assert load(tmp_path / "t.npz")[1].count("snap") == 20


def test_identical_sounds_are_not_good():
    assert not filled(snap_kind="clap").good()


def test_too_few_sounds_cannot_be_saved(tmp_path):
    s = Session()
    for _ in STEPS:
        s.add([])
    assert not s.good()
    with pytest.raises(ValueError):
        s.save(tmp_path / "t.npz")
    assert not (tmp_path / "t.npz").exists()
