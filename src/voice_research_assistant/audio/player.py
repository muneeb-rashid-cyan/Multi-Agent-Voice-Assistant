"""
Real-time audio player for streaming TTS output.

Opens an OutputStream once and writes int16 chunks as they arrive
from the VoicePipeline event stream — no buffering lag.
"""

import numpy as np
import sounddevice as sd
from contextlib import contextmanager
from .. import config


@contextmanager
def audio_player():
    """
    Context manager that yields a callable `play(chunk: np.ndarray)`.
    Keeps the OutputStream open for the duration of the TTS response.

    Example:
        with audio_player() as play:
            async for event in result.stream():
                if event.type == "voice_stream_event_audio":
                    play(event.data)
    """
    stream = sd.OutputStream(
        samplerate=config.SAMPLE_RATE,
        channels=config.CHANNELS,
        dtype=config.DTYPE,
    )
    stream.start()
    try:
        yield stream.write
    finally:
        # Drain: write 0.5s silence so the last TTS chunk isn't cut off
        silence = np.zeros(config.SAMPLE_RATE // 2, dtype=np.int16)
        stream.write(silence)
        stream.stop()
        stream.close()
