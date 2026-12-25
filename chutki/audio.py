"""Microphone capture. Audio is only ever held in memory."""
import subprocess

import numpy as np

SAMPLE_RATE = 16000
FRAME = 160

PAREC = ["parec", "--raw", "--rate=16000", "--channels=1", "--format=s16le",
         "--latency-msec=20"]


class MicError(Exception):
    pass


def frames(cmd=PAREC):
    """Yield float32 frames in [-1, 1] until the recorder fails or ends."""
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError as e:
        raise MicError(str(e)) from e
    try:
        while True:
            data = proc.stdout.read(FRAME * 2)
            if len(data) < FRAME * 2:
                raise MicError("recorder stopped")
            yield np.frombuffer(data, np.int16).astype(np.float32) / 32768
    finally:
        proc.kill()
        proc.wait()
        proc.stdout.close()
