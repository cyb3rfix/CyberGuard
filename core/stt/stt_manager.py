"""STT Manager — selects offline or online backend, with auto-fallback."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from config import settings
from core.stt.offline_stt import OfflineSTT
from core.stt.online_stt import OnlineSTT
from utils.logger import logger


class STTManager:
    """Unified STT interface that wraps both OfflineSTT and OnlineSTT.

    Mode selection:
      - "offline": always use OfflineSTT.
      - "online":  try OnlineSTT; fall back to OfflineSTT on any error.

    prepare() loads whichever backend(s) are needed.
    """

    def __init__(self, mode: str = settings.LLM_MODE) -> None:
        self._mode = mode
        self._offline = OfflineSTT()
        self._online = OnlineSTT()
        self._ready = False

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def prepare(self) -> None:
        """Load both backends when possible.

        STT quality is decoupled from the LLM mode: if a Groq API key is set,
        we always prepare the online whisper-large-v3 backend because it is
        dramatically better at Arabic than the local base model (74M params).
        Offline acts as the network-failure fallback.
        """
        self._offline.prepare()
        # OnlineSTT.prepare() is a no-op when no API key is configured, so it
        # is always safe to call. We attempt it regardless of LLM mode.
        self._online.prepare()
        self._ready = True
        logger.info(
            f"STTManager ready — llm_mode={self._mode}, "
            f"online_stt={'on' if self._online.is_ready else 'off'}"
        )

    @property
    def mode(self) -> str:
        return self._mode

    @mode.setter
    def mode(self, value: str) -> None:
        if value not in ("offline", "online"):
            raise ValueError(f"STT mode must be 'offline' or 'online', got '{value}'")
        self._mode = value
        logger.info(f"STTManager mode changed → {value}")

    # ------------------------------------------------------------------ #
    # Transcription
    # ------------------------------------------------------------------ #

    def transcribe(self, audio: np.ndarray, language: str | None = None) -> str:
        """Transcribe audio, preferring online whisper-large-v3 when available.

        Online STT is always preferred when ready (independent of LLM mode)
        because the local base model is unreliable for Arabic. Falls back
        to offline on network failure.

        Args:
            audio: 1-D float32 array at 16000 Hz.
            language: ISO 639-1 hint or None for auto-detect.

        Returns:
            Transcribed text string.
        """
        if self._online.is_ready:
            try:
                return self._online.transcribe(audio, language=language)
            except Exception as exc:
                logger.warning(f"OnlineSTT failed ({exc}) — falling back to offline")

        return self._offline.transcribe(audio, language=language)

    def transcribe_file(self, path: Path, language: str | None = None) -> str:
        """Transcribe an audio file, preferring online when available.

        Args:
            path: Path to audio file.
            language: ISO 639-1 hint or None for auto-detect.

        Returns:
            Transcribed text string.
        """
        if self._online.is_ready:
            try:
                return self._online.transcribe_file(path, language=language)
            except Exception as exc:
                logger.warning(f"OnlineSTT file failed ({exc}) — falling back to offline")

        return self._offline.transcribe_file(path, language=language)
