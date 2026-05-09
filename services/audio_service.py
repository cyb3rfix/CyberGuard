"""Audio recording and playback service."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Callable, Optional

import numpy as np

from config import settings
from utils.logger import logger
from utils.platform_utils import discover_audio_devices, get_recommended_mic_index


class AudioService:
    """Manages microphone recording and speaker playback.

    Designed to work on Ubuntu (default ALSA) and Raspberry Pi (card 2 USB mic).
    All public methods are thread-safe.
    """

    def __init__(
        self,
        mic_device: Optional[int] = None,
        speaker_device: Optional[int] = None,
        sample_rate_stt: int = settings.SAMPLE_RATE_STT,
        sample_rate_tts: int = settings.SAMPLE_RATE_TTS,
    ) -> None:
        self._mic_device = mic_device if mic_device is not None else get_recommended_mic_index()
        self._speaker_device = speaker_device
        self._sample_rate_stt = sample_rate_stt
        self._sample_rate_tts = sample_rate_tts
        self._lock = threading.Lock()
        self._recording = False
        self._stream: Optional[sd.InputStream] = None
        self._frames: list[np.ndarray] = []

        logger.info(
            f"AudioService init — mic={self._mic_device}, "
            f"speaker={self._speaker_device}, "
            f"stt_rate={self._sample_rate_stt}, tts_rate={self._sample_rate_tts}"
        )

    # ------------------------------------------------------------------ #
    # Device discovery
    # ------------------------------------------------------------------ #

    @staticmethod
    def list_devices() -> dict:
        """Return available audio input/output devices.

        Note: May return an error dict if audio hardware is unavailable.
        """
        return discover_audio_devices()

    # ------------------------------------------------------------------ #
    # Blocking record
    # ------------------------------------------------------------------ #

    def record(self, duration: float) -> np.ndarray:
        """Record audio for a fixed duration and return samples.

        Args:
            duration: Recording length in seconds.

        Returns:
            1-D float32 numpy array at SAMPLE_RATE_STT.
        """
        import sounddevice as sd

        logger.debug(f"Recording {duration}s from device={self._mic_device}")
        with self._lock:
            data = sd.rec(
                int(duration * self._sample_rate_stt),
                samplerate=self._sample_rate_stt,
                channels=1,
                dtype="float32",
                device=self._mic_device,
            )
            sd.wait()
        return data.flatten()

    # ------------------------------------------------------------------ #
    # Push-to-talk (non-blocking stream)
    # ------------------------------------------------------------------ #

    def start_recording(self) -> None:
        """Begin streaming microphone capture (push-to-talk start)."""
        import sounddevice as sd

        with self._lock:
            if self._recording:
                logger.warning("start_recording called while already recording")
                return
            self._frames = []
            self._recording = True
            self._stream = sd.InputStream(
                samplerate=self._sample_rate_stt,
                channels=1,
                dtype="float32",
                device=self._mic_device,
                callback=self._audio_callback,
            )
            self._stream.start()
            logger.debug("Push-to-talk recording started")

    def stop_recording(self) -> np.ndarray:
        """Stop streaming capture and return accumulated samples.

        Returns:
            1-D float32 numpy array.
        """
        with self._lock:
            if not self._recording:
                logger.warning("stop_recording called while not recording")
                return np.array([], dtype="float32")
            self._recording = False
            if self._stream:
                self._stream.stop()
                self._stream.close()
                self._stream = None
            frames = self._frames.copy()
            self._frames = []

        if not frames:
            return np.array([], dtype="float32")

        audio = np.concatenate(frames, axis=0)
        logger.debug(f"Push-to-talk stopped — captured {len(audio)} samples")
        return audio

    def _audio_callback(
        self,
        indata: np.ndarray,
        frames: int,
        time: object,
        status: sd.CallbackFlags,
    ) -> None:
        if status:
            logger.warning(f"Audio callback status: {status}")
        self._frames.append(indata.copy().flatten())

    # ------------------------------------------------------------------ #
    # Playback
    # ------------------------------------------------------------------ #

    def play(self, audio: np.ndarray, sample_rate: Optional[int] = None) -> None:
        """Play a numpy audio array through the speaker.

        Args:
            audio: 1-D float32 numpy array.
            sample_rate: Hz — defaults to SAMPLE_RATE_TTS.
        """
        import sounddevice as sd

        rate = sample_rate or self._sample_rate_tts
        logger.debug(f"Playing {len(audio)} samples @ {rate}Hz on device={self._speaker_device}")
        sd.play(audio, samplerate=rate, device=self._speaker_device)
        sd.wait()

    def play_file(self, path: Path) -> None:
        """Play an audio file (WAV/FLAC/OGG) through the speaker.

        Args:
            path: Path to audio file.
        """
        import soundfile as sf

        audio, rate = sf.read(str(path), dtype="float32")
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        self.play(audio, sample_rate=rate)

    def save_wav(self, audio: np.ndarray, path: Path) -> None:
        """Save a float32 audio array as a WAV file.

        Args:
            audio: 1-D float32 numpy array.
            path: Destination file path.
        """
        import soundfile as sf

        path.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(path), audio, self._sample_rate_stt)
        logger.debug(f"Saved WAV to {path}")
