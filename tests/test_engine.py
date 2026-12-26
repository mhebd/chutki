import time

import numpy as np

from chutki.audio import MicError
from chutki.config import Config
from chutki.engine import Engine


class AlwaysSnap:
    def classify(self, samples, sensitivity):
        return "snap"


def one_sound(**_):
    x = np.zeros(32000, np.float32)
    x[8000:8160] = 0.6 * np.random.default_rng(0).uniform(-1, 1, 160)
    for i in range(0, len(x), 160):
        yield x[i:i + 160]
    while True:
        time.sleep(0.001)
        yield np.zeros(160, np.float32)


def run(cfg, frames, until):
    launched, heard, statuses = [], [], []
    engine = Engine(AlwaysSnap(), lambda: cfg, heard.append, statuses.append,
                    launch=launched.append, frames=frames, retry_s=0)
    engine.start()
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline and not until(launched, heard, statuses):
        time.sleep(0.01)
    time.sleep(0.05)
    engine.stop()
    return launched, heard, statuses


def configured(**kw):
    cfg = Config(**kw)
    cfg.actions["snap"] = "calc.desktop"
    return cfg


def test_trigger_launches_chosen_app():
    launched, heard, _ = run(configured(), one_sound, lambda l, h, s: l)
    assert launched == ["calc.desktop"]
    assert heard == ["snap"]


def test_disabled_launches_nothing():
    launched, _, statuses = run(configured(enabled=False), one_sound, lambda l, h, s: s)
    assert launched == []
    assert statuses == ["off"]


def test_mic_error_reports_status_and_retries():
    tries = []

    def flaky(**_):
        tries.append(1)
        if len(tries) == 1:
            raise MicError("unplugged")
        yield from one_sound()

    launched, _, statuses = run(configured(), flaky, lambda l, h, s: l)
    assert statuses == ["Microphone unavailable", "listening"]
    assert launched == ["calc.desktop"]


def test_unexpected_error_is_shown_and_listening_goes_on():
    class BrokenOnce(AlwaysSnap):
        calls = 0

        def classify(self, samples, sensitivity):
            self.calls += 1
            if self.calls == 1:
                raise ValueError("bad data")
            return "snap"

    launched, statuses = [], []
    engine = Engine(BrokenOnce(), lambda: configured(), lambda t: None, statuses.append,
                    launch=launched.append, frames=one_sound, retry_s=0)
    engine.start()
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline and not launched:
        time.sleep(0.01)
    engine.stop()
    assert statuses[:3] == ["listening", "Listening failed", "listening"]
    assert launched == ["calc.desktop"]


def test_changing_the_icon_setting_reopens_the_recorder():
    cfg, opened = configured(), []

    def recorder(hide_icon):
        opened.append(hide_icon)
        while True:
            time.sleep(0.001)
            yield np.zeros(160, np.float32)

    def until(launched, heard, statuses):
        if statuses:
            cfg.hide_mic_icon = True
        return len(opened) == 2

    run(cfg, recorder, until)
    assert opened == [False, True]
