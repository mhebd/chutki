import time

import gi
import numpy as np
import pytest

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib  # noqa: E402

from chutki.audio import MicError  # noqa: E402
from chutki.model import load  # noqa: E402
from chutki.training_window import TrainingWindow  # noqa: E402

from test_model import burst  # noqa: E402

Adw.init()
pytestmark = pytest.mark.skipif(Gdk.Display.get_default() is None, reason="no display")


def stream(kind, count=20):
    total = count + 2
    x = np.zeros(int(max(total, 61) * 16000), np.float32)
    for n in range(count if kind else 0):
        i = int((1.5 + n) * 16000)
        x[i:i + 6400] = burst(kind, n)[320:6720]
    return (x[i:i + 160] for i in range(0, len(x), 160))


def wait(until):
    deadline = time.monotonic() + 10
    while not until() and time.monotonic() < deadline:
        GLib.MainContext.default().iteration(False)
        time.sleep(0.001)
    assert until()


def window(tmp_path, sources):
    closed = []
    w = TrainingWindow(on_closed=lambda: closed.append(1), path=tmp_path / "t.npz",
                       frames=lambda: sources.pop(0)())
    w.realize()     # GTK ignores close() on a window that was never realised
    return w, closed


def press(w, label):
    wait(lambda: w.button.get_sensitive() and w.button.get_label() == label)
    w.button.emit("clicked")


def test_three_steps_then_save(tmp_path):
    w, closed = window(tmp_path, [lambda: stream("snap"), lambda: stream("clap"),
                                  lambda: stream(None)])
    press(w, "Start")
    press(w, "Start")
    press(w, "Start")
    press(w, "Save")
    wait(lambda: closed)
    assert load(tmp_path / "t.npz")[1].count("clap") == 20
    assert closed == [1]


def test_cancel_keeps_the_old_training(tmp_path):
    (tmp_path / "t.npz").write_bytes(b"old")

    def endless():
        while True:
            yield np.zeros(160, np.float32)

    w, closed = window(tmp_path, [endless])
    press(w, "Start")
    w.close()
    wait(lambda: closed)
    assert (tmp_path / "t.npz").read_bytes() == b"old"
    assert not w.thread.is_alive()


def test_microphone_failure_lets_the_step_be_repeated(tmp_path):
    def broken():
        raise MicError("unplugged")
        yield

    w, _ = window(tmp_path, [broken, lambda: stream("snap")])
    press(w, "Start")
    press(w, "Try again")
    press(w, "Start")   # the clap step is next, so snaps were collected
    w.close()


def test_first_step_says_what_to_do_if_nothing_is_counted(tmp_path):
    w, _ = window(tmp_path, [])
    text = w._page.get_description()
    assert "louder or closer" in text
    w.close()
