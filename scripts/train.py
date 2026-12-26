"""Teach Chutki your snaps and claps. Saves numbers only, never audio."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402

from chutki.audio import frames  # noqa: E402
from chutki.detector import OnsetDetector, Segment  # noqa: E402
from chutki.features import features  # noqa: E402
from chutki.model import PATH, leave_one_out, save  # noqa: E402

WANTED = 20
NOISE_SECONDS = 90


def collect(count=None, seconds=None):
    """Return (features, doubles) for the sounds heard."""
    detector, found, last, doubles = OnsetDetector(), [], None, 0
    source, started = frames(), time.monotonic()
    try:
        for frame in source:
            elapsed = time.monotonic() - started
            events = detector.feed(frame)
            if elapsed < 1.0:       # ignore the click of the Enter key
                continue
            for event in events:
                if isinstance(event, Segment) and event.t >= 1.0:
                    if last is not None and event.t - last < 0.5:
                        doubles += 1
                    last = event.t
                    found.append(features(event.samples))
                    print(f"  heard {len(found)}" + (f" of {count}" if count else ""),
                          flush=True)
            if (count and len(found) >= count) or (seconds and elapsed >= seconds):
                return found[:count], doubles
    finally:
        source.close()


def main():
    x, labels = [], []
    steps = [("snap", f"SNAP {WANTED} times, about a second apart.", WANTED, None),
             ("clap", f"CLAP {WANTED} times, about a second apart.", WANTED, None),
             ("other", f"For {NOISE_SECONDS} seconds TYPE and TALK. Do not snap or clap.",
              None, NOISE_SECONDS)]
    for label, text, count, seconds in steps:
        input(f"\n{text}\nPress Enter, then start. ")
        found, doubles = collect(count, seconds)
        print(f"Got {len(found)} sounds ({doubles} came within half a second of another).")
        x += found
        labels += [label] * len(found)

    x = np.array(x)
    save(PATH, x, labels)
    guesses = leave_one_out(x, labels)
    print("\nResult (each sound guessed from all the others):")
    for label in ("snap", "clap", "other"):
        got = [g for g, l in zip(guesses, labels) if l == label]
        print(f"  {label:5} {len(got):3} sounds -> as snap {got.count('snap')}, "
              f"as clap {got.count('clap')}, ignored {got.count('other')}")
    print(f"\nSaved to {PATH}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped. Nothing saved.")
