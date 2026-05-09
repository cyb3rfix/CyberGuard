"""Online STT using Groq whisper-large-v3-turbo."""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import soundfile as sf

from config import settings
from core.stt.base_stt import BaseSTT
from utils.logger import logger


class OnlineSTT(BaseSTT):
    """Transcribes audio via the Groq whisper-large-v3-turbo API.

    Requires GROQ_API_KEY in environment.  Falls back gracefully if the
    key is missing — transcribe() raises RuntimeError so the caller
    (STTManager) can switch to OfflineSTT.
    """

    def __init__(
        self,
        api_key: str = settings.GROQ_API_KEY,
        model: str = settings.GROQ_STT_MODEL,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._client = None

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def prepare(self) -> None:
        """Instantiate the Groq client (no network call at this point)."""
        if not self._api_key:
            logger.warning("OnlineSTT: no GROQ_API_KEY — online STT unavailable")
            return

        from groq import Groq
        self._client = Groq(api_key=self._api_key)
        logger.info("OnlineSTT client ready")

    @property
    def is_ready(self) -> bool:
        return self._client is not None

    # ------------------------------------------------------------------ #
    # Transcription
    # ------------------------------------------------------------------ #

    def transcribe(self, audio: np.ndarray, language: str | None = None) -> str:
        """Transcribe a float32 audio array via Groq API.

        Encodes the array to an in-memory WAV buffer before sending.

        Args:
            audio: 1-D float32 array at 16000 Hz.
            language: ISO 639-1 hint or None for auto-detect.

        Returns:
            Transcribed text.

        Raises:
            RuntimeError: If client is not prepared.
        """
        if self._client is None:
            raise RuntimeError("OnlineSTT: not ready — missing API key or prepare() not called")

        buf = io.BytesIO()
        sf.write(buf, audio, settings.SAMPLE_RATE_STT, format="WAV", subtype="PCM_16")
        buf.seek(0)
        buf.name = "audio.wav"

        kwargs: dict = {"model": self._model, "file": buf}
        if language:
            kwargs["language"] = language

        response = self._client.audio.transcriptions.create(**kwargs)
        text = response.text.strip()
        logger.debug(f"STT (online): '{text[:80]}…'")
        return text

    def transcribe_file(self, path: Path, language: str | None = None) -> str:
        """Transcribe an audio file via Groq API.

        Args:
            path: Path to audio file (WAV/FLAC/MP3).
            language: ISO 639-1 hint or None for auto-detect.

        Returns:
            Transcribed text.
        """
        if self._client is None:
            raise RuntimeError("OnlineSTT: not ready — missing API key or prepare() not called")

        with open(path, "rb") as f:
            kwargs: dict = {"model": self._model, "file": f}
            if language:
                kwargs["language"] = language
            response = self._client.audio.transcriptions.create(**kwargs)

        text = response.text.strip()
        logger.debug(f"STT file (online): '{text[:80]}…'")
        return text
