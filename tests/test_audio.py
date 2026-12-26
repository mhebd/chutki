import time

import pytest

from chutki.audio import MicError, frames


@pytest.mark.parametrize("cmd", [["false"], ["no-such-recorder"]])
def test_broken_recorder_raises(cmd):
    with pytest.raises(MicError):
        next(frames(cmd))


def test_yields_whole_frames_then_raises_when_recorder_ends():
    got = []
    with pytest.raises(MicError):
        for f in frames(["head", "-c", "700", "/dev/zero"]):
            got.append(f)
    assert [len(f) for f in got] == [160, 160]


def test_stalled_recorder_raises():
    started = time.monotonic()
    with pytest.raises(MicError):
        next(frames(["sleep", "10"], stall_s=0.2))
    assert time.monotonic() - started < 2
