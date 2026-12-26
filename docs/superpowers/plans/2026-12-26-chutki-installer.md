# Chutki installer implementation plan

**Spec:** `docs/superpowers/specs/2026-12-26-chutki-installer-design.md`
**Execution:** in the current session, then one independent review.

## Global constraints
- Runtime uses only apt packages; audio is never saved; tests first.

## Review focus
Cancel or close mid-training; microphone failure mid-training; too few sounds;
two engines holding the microphone; a source install's old menu/login entries.

## Tasks
1. `chutki/trainer.py`: `STEPS`, `collect(count, seconds, frames, on_heard, cancel)`
   (audio-clock, skips the first second, returns None if cancelled), `Session`
   (step, `add(found)`, `done`, `score()`, `good()`, `save(path)`). Spread in
   `classifier.py` uses snap and clap samples only. `scripts/train.py` uses it.
2. `chutki/training_window.py`: screen over `Session`; `ui.py` stops the engine
   while it is open, restarts it on close, opens it when training is unusable,
   adds **Train again**, and refreshes the login entry at startup.
3. `scripts/build_deb.sh`, `data/io.github.chutki.svg`, `__version__ = "1.0.0"`.
4. `README.md`.
