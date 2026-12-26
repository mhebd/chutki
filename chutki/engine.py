"""Background thread: microphone -> detector -> classifier -> app."""
import logging
import threading

from . import apps, audio
from .detector import OnsetDetector, Segment
from .sequencer import Sequencer


class Engine:
    def __init__(self, classifier, get_config, on_heard, on_status,
                 launch=apps.launch, frames=audio.frames, retry_s=3.0):
        self._classifier = classifier
        self._config = get_config
        self._on_heard = on_heard
        self._on_status = on_status
        self._launch = launch
        self._frames = frames
        self._retry_s = retry_s
        self._status = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop.set()
        self._thread.join(timeout=2)

    def _set_status(self, status):
        if status != self._status:
            self._status = status
            self._on_status(status)

    def _run(self):
        while not self._stop.is_set():
            if not self._config().enabled:
                self._set_status("off")
                self._stop.wait(0.2)
                continue
            try:
                self._listen()
            except audio.MicError:
                self._set_status("Microphone unavailable")
                self._stop.wait(self._retry_s)
            except Exception:   # never let the listener die without saying so
                logging.exception("listening failed")
                self._set_status("Listening failed")
                self._stop.wait(self._retry_s)

    def _listen(self):
        """Listen until stopped or switched off; closing releases the microphone."""
        detector, sequencer, fed = OnsetDetector(), Sequencer(), 0
        hidden = self._config().hide_mic_icon
        source = self._frames(hide_icon=hidden)
        try:
            for frame in source:
                cfg = self._config()
                if (self._stop.is_set() or not cfg.enabled
                        or cfg.hide_mic_icon != hidden):
                    return      # _run() reopens the recorder if still wanted
                self._set_status("listening")
                for event in detector.feed(frame):
                    if isinstance(event, Segment):
                        sequencer.label(event.t, self._classifier.classify(
                            event.samples, cfg.sensitivity))
                    else:
                        sequencer.onset(event.t)
                fed += len(frame)
                trigger = sequencer.tick(fed / audio.SAMPLE_RATE)
                if trigger:
                    self._on_heard(trigger)
                    self._launch(cfg.actions.get(trigger))
        finally:
            source.close()
