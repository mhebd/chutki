"""Desktop entries: the app menu item and start-at-login."""
import sys
from pathlib import Path

NAME = "io.github.chutki.desktop"
AUTOSTART = Path.home() / ".config" / "autostart" / NAME
MENU = Path.home() / ".local" / "share" / "applications" / NAME
RUN = Path(__file__).resolve().parent.parent / "run.py"


def entry(background=False):
    flag = " --background" if background else ""
    return ("[Desktop Entry]\nType=Application\nName=Chutki\n"
            "Comment=Open apps with a snap or a clap\n"
            "Icon=audio-input-microphone\nTerminal=false\n"
            f'Exec="{sys.executable}" "{RUN}"{flag}\n')


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def set_enabled(on, path=AUTOSTART):
    if on:
        write(path, entry(background=True))
    else:
        Path(path).unlink(missing_ok=True)
