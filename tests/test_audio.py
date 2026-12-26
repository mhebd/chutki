import time

import numpy as np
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


@pytest.mark.parametrize("hide_icon, label", [
    (False, ""), (True, "application.id=org.PulseAudio.pavucontrol")])
def test_recorder_is_labelled_only_when_hiding_the_icon(monkeypatch, hide_icon, label):
    monkeypatch.delenv("PULSE_PROP", raising=False)
    echo = ["sh", "-c", 'printf "%-320s" "$PULSE_PROP"']   # exactly one frame
    frame = next(frames(echo, hide_icon=hide_icon))
    assert (frame * 32768).astype(np.int16).tobytes().decode().rstrip() == label
