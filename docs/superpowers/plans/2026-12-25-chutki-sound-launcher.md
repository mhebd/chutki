# Chutki Sound Launcher Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A desktop app that opens a chosen application on a finger snap, one clap or two claps.

**Architecture:** `parec` streams microphone audio. A loudness-onset detector finds each sharp sound and cuts it out, YAMNet labels the cut as snap, clap or neither, and a sequencer turns labels into one of three triggers. One GTK4 process holds the listener and the settings window.

**Tech Stack:** Python 3.12, GTK4 + libadwaita (system `gi`), numpy, ai-edge-litert, pytest, `parec`.

**Spec:** `docs/superpowers/specs/2026-12-25-chutki-sound-launcher-design.md`

## Global Constraints

- Zorin OS 18.2, GNOME on Wayland, Python 3.12.
- Audio stays in memory on this PC. Never write it to disk or send it anywhere.
- Trigger names, used everywhere: `"snap"`, `"clap"`, `"double_clap"`.
- Audio: 16000 Hz, mono, float32 in [-1, 1]; frame = 160 samples.
- A missed trigger is better than a false one.
- Python packages go in `.venv` (created with `--system-site-packages`), never system-wide.
- Downloads (pip packages, model, class list) need the user's OK first.

## Review Focus

1. Microphone missing, unplugged or `parec` exits: window shows "Microphone unavailable", retries every 3 s (Task 5).
2. Three or more claps, or applause: nothing opens (Task 3).
3. A chosen app was uninstalled: row shows "Not selected", trigger does nothing, no crash (Task 4).
4. Settings file corrupt or partly filled: defaults are used (Task 4).
5. Constant noise such as TV or fan: no onsets from a steady signal (Task 1).

---

### Task 1: Setup, microphone capture, onset detector

**Files:**
- Create: `requirements.txt`, `scripts/setup.sh`, `.gitignore`, `chutki/__init__.py`, `chutki/audio.py`, `chutki/detector.py`
- Test: `tests/test_detector.py`

**Interfaces:**
- Produces: `SAMPLE_RATE = 16000`, `FRAME = 160`; `audio.frames() -> Iterator[np.ndarray]` (raises `audio.MicError` when `parec` is missing or ends); `OnsetDetector().feed(frame: np.ndarray) -> list[Event]`, where `Event` is `Onset(t: float)` or `Segment(t: float, samples: np.ndarray)` and `t` is seconds of audio fed so far.

- [ ] **Step 1: Set up.** `git init`. `requirements.txt`: `numpy`, `ai-edge-litert`, `pytest`. `setup.sh`: `python3 -m venv --system-site-packages .venv && .venv/bin/pip install -r requirements.txt`. `.gitignore`: `.venv/`, `models/`, `__pycache__/`. Run `bash scripts/setup.sh`; expected: exit 0.

- [ ] **Step 2: Write the failing tests**

```python
def click(at_s, total_s=2.0, amp=0.6):  # silence with 10 ms noise bursts
    x = np.zeros(int(total_s * 16000), np.float32)
    for t in at_s:
        i = int(t * 16000)
        x[i:i+160] = amp * np.random.default_rng(0).uniform(-1, 1, 160)
    return x

def run(x):
    d = OnsetDetector()
    return [e for i in range(0, len(x), 160) for e in d.feed(x[i:i+160])]

def test_one_click_gives_one_onset_and_one_segment():
    ev = run(click([0.5]))
    assert [type(e) for e in ev] == [Onset, Segment]
    assert abs(ev[0].t - 0.5) < 0.03
    assert len(ev[1].samples) == 15600

def test_two_clicks_300ms_apart_are_two_onsets():
    ev = run(click([0.5, 0.8]))
    assert sum(isinstance(e, Onset) for e in ev) == 2
    first = next(e for e in ev if isinstance(e, Segment))
    assert np.abs(first.samples[int(0.2*16000):]).max() == 0  # second clap not inside

def test_silence_and_steady_noise_give_nothing():
    assert run(np.zeros(32000, np.float32)) == []
    steady = np.random.default_rng(1).uniform(-0.3, 0.3, 80000).astype(np.float32)
    assert [e for e in run(steady) if e.t > 1.0] == []
```

- [ ] **Step 3: Run** `.venv/bin/pytest tests/test_detector.py -v`; expected: FAIL (import error).

- [ ] **Step 4: Implement.** An onset is a frame whose peak is at least `max(0.08, 8 * noise_rms)` when the previous 3 frames stayed below half of that, and at least 0.12 s after the last onset. `noise_rms` is an exponential average of frame RMS with alpha 0.02. A segment starts 0.02 s before its onset, ends at onset + 0.4 s or 0.02 s before the next onset, and is zero-padded to 15600 samples. `audio.frames()` reads `parec --raw --rate=16000 --channels=1 --format=s16le --latency-msec=20` and divides by 32768.

- [ ] **Step 5: Run** the tests; expected: PASS. Commit `feat: microphone capture and onset detection`.

### Task 2: Classifier and microphone test (go / no-go)

**Files:**
- Create: `chutki/classifier.py`, `scripts/get_model.sh`, `scripts/mic_test.py`
- Test: `tests/test_classifier.py`

**Interfaces:**
- Consumes: `audio.frames()`, `OnsetDetector`.
- Produces: `decide(snap: float, clap: float, sensitivity: float) -> str | None`; `Classifier(model_dir: Path).classify(samples: np.ndarray, sensitivity: float) -> str | None` returning `"snap"`, `"clap"` or `None`, with `Classifier.scores(samples) -> tuple[float, float]`.

- [ ] **Step 1: Ask the user's OK, then download** into `models/`: `yamnet.tflite` (about 4 MB, `https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/latest/yamnet.tflite`) and `yamnet_class_map.csv` (about 15 KB, `https://raw.githubusercontent.com/tensorflow/models/master/research/audioset/yamnet/yamnet_class_map.csv`). Look classes up by display name `Finger snapping` and `Clapping`, never by number.

- [ ] **Step 2: Write the failing tests**

```python
@pytest.mark.parametrize("snap,clap,sens,want", [
    (0.8, 0.1, 0.5, "snap"),
    (0.1, 0.8, 0.5, "clap"),
    (0.2, 0.2, 0.5, None),   # threshold 0.30
    (0.2, 0.0, 1.0, "snap"), # threshold 0.10
    (0.4, 0.0, 0.0, None),   # threshold 0.50
])
def test_decide(snap, clap, sens, want):
    assert decide(snap, clap, sens) == want

def test_silence_is_nothing():
    assert Classifier(Path("models")).classify(np.zeros(15600, np.float32), 1.0) is None
```

- [ ] **Step 3: Run** `.venv/bin/pytest tests/test_classifier.py -v`; expected: FAIL.

- [ ] **Step 4: Implement.** Threshold is `0.5 - 0.4 * sensitivity`; return the higher of the two classes if it reaches the threshold.

- [ ] **Step 5: Run** the tests; expected: PASS.

- [ ] **Step 6: Write `mic_test.py`**: print time, both scores and the decision for every segment.

- [ ] **Step 7: Test with the user.** 20 snaps and 20 claps at normal sitting distance, then 2 minutes of typing and talking. **Pass:** at least 16 of 20 each, at most 1 false label. **Fail:** stop, report the numbers, and ask about training on the user's own sounds (spec approach 3).

- [ ] **Step 8: Commit** `feat: snap and clap classifier`.

### Task 3: Sequencer

**Files:**
- Create: `chutki/sequencer.py`
- Test: `tests/test_sequencer.py`

**Interfaces:**
- Produces: `Sequencer().onset(t)`, `.label(t, label: str | None)`, `.tick(now) -> str | None` (a trigger name). `t` is the onset time that the label belongs to.

- [ ] **Step 1: Write the failing tests**

```python
def play(*sounds, until=5.0):  # sounds: (time, label)
    s, out = Sequencer(), []
    events = sorted([(t, "on", l, t) for t, l in sounds] + [(t + 0.4, "lab", l, t) for t, l in sounds])
    for i in range(int(until * 100)):
        now = i / 100
        while events and events[0][0] <= now:
            _, kind, l, t = events.pop(0)
            s.onset(t) if kind == "on" else s.label(t, l)
        if r := s.tick(now):
            out.append(r)
    return out

def test_snap():          assert play((1.0, "snap")) == ["snap"]
def test_one_clap():      assert play((1.0, "clap")) == ["clap"]
def test_double_clap():   assert play((1.0, "clap"), (1.3, "clap")) == ["double_clap"]
def test_late_second():   assert play((1.0, "clap"), (3.5, "clap")) == ["clap", "clap"]
def test_three_claps():   assert play((1.0, "clap"), (1.3, "clap"), (1.6, "clap")) == []
def test_applause():      assert play(*[(1 + i * 0.2, "clap") for i in range(12)]) == []
def test_noise():         assert play((1.0, None)) == []
def test_cooldown():      assert play((1.0, "snap"), (1.8, "snap")) == ["snap"]
```

- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_sequencer.py -v`; expected: FAIL.

- [ ] **Step 3: Implement.** Onsets no more than 0.5 s apart form one group. A group closes 0.5 s after its last onset and once all its labels have arrived. One snap → `"snap"`; one clap → `"clap"`; two claps → `"double_clap"`; anything with 3 or more onsets → nothing. Unlabelled (`None`) onsets are ignored when counting a group of 1 or 2. Ignore triggers for 2 s after firing.

- [ ] **Step 4: Run** the tests; expected: PASS. Commit `feat: trigger sequencing`.

### Task 4: Settings file and app launching

**Files:**
- Create: `chutki/config.py`, `chutki/apps.py`
- Test: `tests/test_config.py`, `tests/test_apps.py`

**Interfaces:**
- Produces: dataclass `Config(enabled: bool = True, sensitivity: float = 0.5, start_at_login: bool = False, actions: dict[str, str | None])` with all three triggers defaulting to `None`; `config.load(path) -> Config`, `config.save(cfg, path)`; default path `~/.config/chutki/config.json`. `apps.installed() -> list[tuple[str, str]]` (desktop id, name, sorted by name, visible apps only); `apps.launch(app_id: str | None) -> bool`.

- [ ] **Step 1: Write the failing tests**

```python
def test_missing_file_gives_defaults(tmp_path):
    assert load(tmp_path / "none.json") == Config()

@pytest.mark.parametrize("text", ["", "{broken", "[1]", '{"sensitivity": "high"}'])
def test_bad_file_gives_defaults(tmp_path, text):
    p = tmp_path / "c.json"; p.write_text(text)
    assert load(p) == Config()

def test_round_trip(tmp_path):
    c = Config(sensitivity=0.7); c.actions["snap"] = "org.gnome.Calculator.desktop"
    save(c, tmp_path / "a" / "c.json")
    assert load(tmp_path / "a" / "c.json") == c

def test_launch_unknown_or_unset_returns_false():
    assert launch(None) is False
    assert launch("no-such-app.desktop") is False
```

- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_config.py tests/test_apps.py -v`; expected: FAIL.

- [ ] **Step 3: Implement** with `Gio.AppInfo.get_all()`, `should_show()` and `Gio.DesktopAppInfo.new()` (it raises `TypeError` for an unknown id).

- [ ] **Step 4: Run** the tests; expected: PASS.

- [ ] **Step 5: Check window focus with the user.** Launch a chosen app 5 s after starting a script, while the user works in another window, once with the app closed and once already open. Report whether it comes to the front. If it does not, tell the user and agree a fix before Task 6.

- [ ] **Step 6: Commit** `feat: settings and app launching`.

### Task 5: Engine

**Files:**
- Create: `chutki/engine.py`
- Test: `tests/test_engine.py`

**Interfaces:**
- Consumes: everything above.
- Produces: `Engine(classifier, get_config: Callable[[], Config], on_heard: Callable[[str], None], on_status: Callable[[str], None], launch=apps.launch, frames=audio.frames)` with `start()` and `stop()` (background thread). Status is `"listening"`, `"off"` or `"Microphone unavailable"`. `on_heard` receives each trigger name.

- [ ] **Step 1: Write the failing tests** with a fake `frames` and a fake classifier that returns `"snap"`: `test_trigger_launches_chosen_app` (launch called once with the configured id), `test_disabled_launches_nothing`, `test_mic_error_reports_status_and_retries` (`frames` raises `MicError` once, then yields; statuses are `["Microphone unavailable", "listening"]`). The retry delay is a constructor argument `retry_s=3.0`, set to 0 in the test.

- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_engine.py -v`; expected: FAIL.

- [ ] **Step 3: Implement** the loop: frame → detector → sequencer (classifying each `Segment`) → `launch`. When `enabled` is false, stop `parec` so the microphone is released.

- [ ] **Step 4: Run** the tests; expected: PASS. Commit `feat: listening engine`.

### Task 6: Settings window

**Files:**
- Create: `chutki/ui.py`, `chutki/__main__.py`

**Interfaces:**
- Consumes: `Engine`, `Config`, `apps.installed()`.
- Produces: `python -m chutki [--background]`; application id `io.github.chutki`.

- [ ] **Step 1: Build the window** with `Adw.PreferencesWindow`: `Listening` switch; rows `Finger snap`, `One clap`, `Two claps`, each an `Adw.ComboRow` with search, first choice `Not selected`; `Sensitivity` slider; `Start at login` switch; `Last heard` row showing the status or the last trigger; `Quit` button. Every change saves at once. UI updates from the engine go through `GLib.idle_add`.

- [ ] **Step 2: Background behaviour.** `app.hold()`; closing the window hides it; launching again shows it; `--background` starts with no window.

- [ ] **Step 3: Check by hand:** run `.venv/bin/python -m chutki`, choose three apps, try each sound, close the window, try again, reopen. Expected: all three open their apps and the choices are still there.

- [ ] **Step 4: Commit** `feat: settings window`.

### Task 7: Install, start at login, tune

**Files:**
- Create: `chutki/autostart.py`, `scripts/install.sh`, `README.md`
- Test: `tests/test_autostart.py`

**Interfaces:**
- Produces: `autostart.set_enabled(on: bool, path=~/.config/autostart/io.github.chutki.desktop)`.

- [ ] **Step 1: Write the failing test** `test_enable_then_disable`: after `True` the file exists and contains `--background`; after `False` it is gone; a second `False` does not raise.

- [ ] **Step 2: Implement** and connect it to the `Start at login` switch. Run `.venv/bin/pytest`; expected: all PASS.

- [ ] **Step 3: `install.sh`** writes `~/.local/share/applications/io.github.chutki.desktop` with absolute paths, so Chutki appears in the app menu. `README.md`: setup, install, uninstall.

- [ ] **Step 4: Tune with the user:** 10 minutes of normal use with TV or music and typing. Expected: no false openings. Raise the threshold or onset floor if there are any, and rerun the tests.

- [ ] **Step 5: Log out and in** (user does this) and confirm it is listening. Commit `feat: install and start at login`.
