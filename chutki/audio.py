"""Microphone capture. Audio is only ever held in memory."""
import os
import select
import subprocess

import numpy as np

SAMPLE_RATE = 16000
FRAME = 160

PAREC = ["parec", "--raw", "--rate=16000", "--channels=1", "--format=s16le",
         "--latency-msec=20"]
STALL = 1.0  # seconds without audio before the recorder counts as dead
# GNOME shows no mic icon for recorders with this id (volume tools showing a level).
# Borrowing it is how the "Hide system mic icon" setting works.
NO_ICON = "application.id=org.PulseAudio.pavucontrol"


class MicError(Exception):
    pass


def frames(cmd=PAREC, stall_s=STALL, hide_icon=False):
    """Yield float32 frames in [-1, 1] until the recorder fails or ends."""
    env = {**os.environ, "PULSE_PROP": NO_ICON} if hide_icon else None
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                env=env)
    except OSError as e:
        raise MicError(str(e)) from e
    try:
        fd, pending = proc.stdout.fileno(), b""
        while True:
            while len(pending) < FRAME * 2:
                if not select.select([fd], [], [], stall_s)[0]:
                    raise MicError("recorder stalled")
                chunk = os.read(fd, 4096)
                if not chunk:
                    raise MicError("recorder stopped")
                pending += chunk
            data, pending = pending[:FRAME * 2], pending[FRAME * 2:]
            yield np.frombuffer(data, np.int16).astype(np.float32) / 32768
    finally:
        proc.kill()
        proc.wait()
        proc.stdout.close()
