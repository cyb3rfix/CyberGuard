"""Abstract base for Speech-to-Text providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import numpy as np


class BaseSTT(ABC):
    """Common interface for all STT backends."""

    @abstractmethod
    def transcribe(self, audio: np.ndarray, language: str | None = None) -> str:
        """Transcribe a float32 audio array.

        Args:
            audio: 1-D float32 array at 16000 Hz.
            language: ISO 639-1 hint ('ar', 'en', …). None = auto-detect.

        Returns:
            Transcribed text string.
        """

    @abstractmethod
    def transcribe_file(self, path: Path, language: str | None = None) -> str:
        """Transcribe an audio file.

        Args:
            path: Path to WAV/FLAC/MP3 file.
            language: ISO 639-1 hint or None for auto-detect.

        Returns:
            Transcribed text string.
        """
