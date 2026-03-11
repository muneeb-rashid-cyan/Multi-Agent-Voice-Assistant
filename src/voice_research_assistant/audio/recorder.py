"""
Push-to-talk audio recorder.

Usage:
    Press ENTER to start recording.
    Press ENTER again to stop.
    Returns a numpy int16 array at 24 kHz mono.
"""

import threading
import numpy as np
import sounddevice as sd
from .. import config


def record_push_to_talk() -> np.ndarray:
    """
    Block until the user presses Enter, record until they press Enter again.
    Returns recorded audio as a (N,) int16 numpy array at SAMPLE_RATE Hz.
    """
    chunks: list[np.ndarray] = []
    stop_event = threading.Event()

    def _stream_callback(indata: np.ndarray, frames: int, time, status):
        if status:
            print(f"[recorder] warning: {status}")
        chunks.append(indata.copy())

    input("Press ENTER to start recording...")

    stream = sd.InputStream(
        samplerate=config.SAMPLE_RATE,
        channels=config.CHANNELS,
        dtype=config.DTYPE,
        callback=_stream_callback,
    )

    with stream:
        print("Recording... Press ENTER to stop.")
        input()
        stop_event.set()

    if not chunks:
        return np.zeros(config.SAMPLE_RATE, dtype=np.int16)  # 1s silence fallback

    audio = np.concatenate(chunks, axis=0)

    # Flatten to 1-D if sounddevice returned (N, 1)
    if audio.ndim == 2:
        audio = audio[:, 0]

    return audio.astype(np.int16)
