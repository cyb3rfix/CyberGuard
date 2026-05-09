"""Offline STT using faster-whisper (Whisper base, CPU int8)."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from config import settings
from core.stt.base_stt import BaseSTT
from utils.logger import logger


class OfflineSTT(BaseSTT):
    """Wraps faster-whisper WhisperModel for local CPU inference.

    The model is loaded lazily on first use via prepare(), keeping
    constructor cost near zero.
    """

    def __init__(
        self,
        model_size: str = settings.WHISPER_MODEL_SIZE,
        model_dir: Path = settings.WHISPER_MODEL_DIR,
        device: str = settings.WHISPER_DEVICE,
        compute_type: str = settings.WHISPER_COMPUTE_TYPE,
    ) -> None:
        self._model_size = model_size
        self._model_dir = model_dir
        self._device = device
        self._compute_type = compute_type
        self._model = None

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def prepare(self) -> None:
        """Load (and optionally download) the Whisper model."""
        from faster_whisper import WhisperModel

        logger.info(
            f"Loading Whisper '{self._model_size}' from {self._model_dir} "
            f"({self._device}/{self._compute_type})"
        )
        self._model = WhisperModel(
            self._model_size,
            device=self._device,
            compute_type=self._compute_type,
            download_root=str(self._model_dir),
        )
        logger.info("Whisper model ready")

    @property
    def is_ready(self) -> bool:
        return self._model is not None

    # ------------------------------------------------------------------ #
    # Transcription
    # ------------------------------------------------------------------ #

    def transcribe(self, audio: np.ndarray, language: str | None = None) -> str:
        """Transcribe a float32 audio array.

        Args:
            audio: 1-D float32 array at 16000 Hz.
            language: ISO 639-1 hint or None for auto-detect.

        Returns:
            Transcribed text.
        """
        if self._model is None:
            raise RuntimeError("OfflineSTT: call prepare() before transcribe()")

        segments, info = self._model.transcribe(
            audio,
            language=language,
            beam_size=5,
            vad_filter=True,
        )
        text = " ".join(seg.text.strip() for seg in segments).strip()
        logger.debug(f"STT (offline): '{text[:80]}…' lang={info.language}")
        return text

    def transcribe_file(self, path: Path, language: str | None = None) -> str:
        """Transcribe an audio file.

        Args:
            path: Path to audio file (WAV/FLAC/MP3).
            language: ISO 639-1 hint or None for auto-detect.

        Returns:
            Transcribed text.
        """
        if self._model is None:
            raise RuntimeError("OfflineSTT: call prepare() before transcribe_file()")

        segments, info = self._model.transcribe(
            str(path),
            language=language,
            beam_size=5,
            vad_filter=True,
        )
        text = " ".join(seg.text.strip() for seg in segments).strip()
        logger.debug(f"STT file (offline): '{text[:80]}…' lang={info.language}")
        return text
