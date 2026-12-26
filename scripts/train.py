"""Train from the terminal. The app has the same steps under "Train again"."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chutki.model import PATH  # noqa: E402
from chutki.trainer import Session, collect  # noqa: E402


def main():
    session = Session()
    while not session.done:
        _, text, count, seconds = session.step
        input(f"\n{text}\nPress Enter, then start. ")
        session.add(collect(count, seconds,
                            on_heard=lambda n: print(f"  heard {n}", flush=True)))
    for label, (right, total) in session.score().items():
        print(f"{label}: told apart {right} of {total}")
    if not session.good():
        print("That is not reliable enough. Consider training again.")
    session.save()
    print(f"Saved to {PATH}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, ValueError) as e:
        print(f"\nNothing saved. {e}")
