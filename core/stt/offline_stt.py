"""Offline STT using faster-whisper (Whisper base, CPU int8)."""

from __future__ import annotations

from pathlib import Path
from typing import List

import numpy as np

from config import settings
from core.stt.base_stt import BaseSTT
from utils.logger import logger

# Common Whisper hallucinations for quiet/silent audio — discard these results.
_HALLUCINATIONS: frozenset[str] = frozenset({
    "thank you", "thank you.", "thanks", "thanks.",
    "شكراً", "شكرا", "شكراً لك", "شكراً.",
    "thanks for watching", "thanks for watching.",
    ".", "",
})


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
            Transcribed text, or empty string if audio is silent/hallucinated.
        """
        if self._model is None:
            raise RuntimeError("OfflineSTT: call prepare() before transcribe()")

        # NOTE: do NOT pass any initial_prompt — Whisper treats the prompt as
        # decoder context, so seed words leak into the output for short or
        # quiet clips. We previously seeded with "مرحبا. Hello." and the model
        # began returning "Hello." for every utterance. Rely on auto-detect +
        # vad_filter + the _HALLUCINATIONS post-filter to handle silence.
        segments, info = self._model.transcribe(
            audio,
            language=language,
            beam_size=5,
            vad_filter=True,
        )

        segs: List = list(segments)

        if not segs:
            logger.info("STT (offline): no segments returned — silent audio")
            return ""

        # Discard if ALL segments report high no-speech probability
        avg_no_speech = sum(s.no_speech_prob for s in segs) / len(segs)
        if avg_no_speech > 0.6:
            logger.info(
                f"STT (offline): avg_no_speech_prob={avg_no_speech:.2f} → discarding"
            )
            return ""

        text = " ".join(seg.text.strip() for seg in segs).strip()

        # Filter common Whisper hallucinations produced for quiet/noisy audio
        if text.lower().rstrip(".!؟?") in {h.rstrip(".!؟?") for h in _HALLUCINATIONS}:
            logger.info(f"STT (offline): hallucination discarded: {text!r}")
            return ""

        logger.info(
            f"STT (offline): detected_lang={info.language!r} "
            f"no_speech={avg_no_speech:.2f} → {text[:80]!r}"
        )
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
