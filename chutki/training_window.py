"""The screen that learns the user's snaps and claps."""
import threading

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk  # noqa: E402

from . import audio, model  # noqa: E402
from .trainer import STEPS, Session, collect  # noqa: E402


class TrainingWindow(Adw.Window):
    def __init__(self, on_closed, path=model.PATH, frames=audio.frames, **properties):
        super().__init__(title="Train Chutki", default_width=460, default_height=520,
                         modal=True, **properties)
        self._on_closed = on_closed
        self._path = path
        self._frames = frames
        self._action = None
        self._cancel = threading.Event()
        self.thread = None

        self._page = Adw.StatusPage(icon_name="audio-input-microphone-symbolic",
                                    vexpand=True)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12,
                      halign=Gtk.Align.CENTER)
        self._progress = Gtk.Label(css_classes=["title-1"])
        self.button = Gtk.Button(css_classes=["suggested-action", "pill"])
        self.button.connect("clicked", lambda _: self._action())
        self._retry = Gtk.Button(label="Try again", css_classes=["pill"], visible=False)
        self._retry.connect("clicked", lambda _: self._restart())
        cancel = Gtk.Button(label="Cancel", css_classes=["flat"])
        cancel.connect("clicked", lambda _: self.close())
        for child in (self._progress, self.button, self._retry, cancel):
            box.append(child)
        self._page.set_child(box)
        view = Adw.ToolbarView(content=self._page)
        view.add_top_bar(Adw.HeaderBar())
        self.set_content(view)
        self.connect("close-request", self._closing)
        self._restart()

    def _offer(self, label, action):
        self._action = action
        self.button.set_label(label)
        self.button.set_sensitive(True)

    def _restart(self):
        self._session = Session()
        self._retry.set_visible(False)
        self._ready()

    def _ready(self):
        _, text, count, _ = self._session.step
        self._page.set_title(f"Step {self._session.number} of {len(STEPS)}")
        self._page.set_description(text + "\nPress Start, wait a moment, then begin."
                                   + ("\nIf the count does not go up, try louder or closer."
                                      if count else ""))
        self._progress.set_label("")
        self._offer("Start", self._record)

    def _record(self):
        _, text, count, seconds = self._session.step
        self._page.set_description(text)
        self.button.set_sensitive(False)
        self.button.set_label("Listening…")
        self._progress.set_label(f"0 of {count}" if count else "0 sounds")

        def heard(n):
            GLib.idle_add(self._progress.set_label,
                          f"{n} of {count}" if count else f"{n} sounds")

        def run():
            try:
                found = collect(count, seconds, frames=self._frames,
                                on_heard=heard, cancel=self._cancel)
            except audio.MicError:
                GLib.idle_add(self._mic_failed)
            else:
                if found is not None:
                    GLib.idle_add(self._recorded, found)

        self.thread = threading.Thread(target=run, daemon=True)
        self.thread.start()

    def _mic_failed(self):
        self._page.set_title("Microphone unavailable")
        self._page.set_description("Check that a microphone is connected, then try again.")
        self._progress.set_label("")
        self._offer("Try again", self._ready)

    def _recorded(self, found):
        self._session.add(found)
        if self._session.done:
            self._finished()
        else:
            self._ready()

    def _finished(self):
        score = self._session.score()
        lines = [f"{name}: told apart {score[key][0]} of {score[key][1]}"
                 for key, name in (("snap", "Snaps"), ("clap", "Claps"))]
        self._progress.set_label("")
        if not self._session.usable():
            self._page.set_title("Not enough sounds")
            self._offer("Try again", self._restart)
        elif self._session.good():
            self._page.set_title("Ready")
            self._offer("Save", self._save)
        else:
            self._page.set_title("Not very reliable")
            lines.append("Training again in a quieter place is recommended.")
            self._retry.set_visible(True)
            self._offer("Save anyway", self._save)
        self._page.set_description("\n".join(lines))

    def _save(self):
        try:
            self._session.save(self._path)
        except OSError as error:
            self._page.set_description(f"Could not save: {error}")
            return
        self.close()

    def _closing(self, _):
        self._cancel.set()
        if self.thread:
            self.thread.join(timeout=2)
        self._on_closed()
        return False
