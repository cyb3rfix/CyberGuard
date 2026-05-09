"""Audio recording and playback helpers."""

from __future__ import annotations

from typing import Optional


def record_audio(
    duration: float,
    sample_rate: int = 16000,
    device: Optional[int] = None,
) -> np.ndarray:
    """Record audio from microphone for a fixed duration.

    Args:
        duration: Recording length in seconds.
        sample_rate: Sample rate in Hz.
        device: sounddevice device index, or None for system default.

    Returns:
        1-D float32 numpy array of audio samples.
    """
    import numpy as np  # noqa: F401 — kept for type hint
    import sounddevice as sd

    samples = sd.rec(
        int(duration * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype="float32",
        device=device,
    )
    sd.wait()
    return samples.flatten()


def play_audio(
    audio: np.ndarray,
    sample_rate: int = 22050,
    device: Optional[int] = None,
) -> None:
    """Play a numpy audio array through the speaker.

    Args:
        audio: 1-D float32 numpy array.
        sample_rate: Sample rate in Hz.
        device: sounddevice device index, or None for system default.
    """
    import numpy as np  # noqa: F401 — kept for type hint
    import sounddevice as sd

    sd.play(audio, samplerate=sample_rate, device=device)
    sd.wait()
