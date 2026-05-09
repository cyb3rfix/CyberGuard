"""TTS using Piper, with espeak-ng fallback."""

from __future__ import annotations

import io
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

import numpy as np

from config import settings
from utils.logger import logger
from utils.text_utils import detect_language


class PiperTTS:
    """Text-to-speech via Piper ONNX voices.

    Language is auto-detected from input text unless overridden.
    Falls back to espeak-ng if Piper is unavailable.

    Voice files must exist at TTS_VOICE_AR / TTS_VOICE_EN (see settings).
    Download them via scripts/download_models.sh.
    """

    def __init__(
        self,
        voice_ar: Path = settings.TTS_VOICE_AR,
        voice_en: Path = settings.TTS_VOICE_EN,
        sample_rate: int = settings.SAMPLE_RATE_TTS,
    ) -> None:
        self._voice_ar = voice_ar
        self._voice_en = voice_en
        self._sample_rate = sample_rate
        self._piper_available: Optional[bool] = None

    # ------------------------------------------------------------------ #
    # Backend detection
    # ------------------------------------------------------------------ #

    def _check_piper(self) -> bool:
        """Return True if piper-tts Python package is importable."""
        if self._piper_available is not None:
            return self._piper_available

        try:
            import piper  # noqa: F401
            self._piper_available = True
        except ImportError:
            logger.warning("piper-tts not importable — will use espeak-ng fallback")
            self._piper_available = False

        return self._piper_available

    def _voice_for(self, lang: str) -> Path:
        return self._voice_ar if lang == "ar" else self._voice_en

    # ------------------------------------------------------------------ #
    # Synthesis
    # ------------------------------------------------------------------ #

    def synthesize(self, text: str, language: str | None = None) -> np.ndarray:
        """Convert text to a float32 audio array.

        Args:
            text: Input text (Arabic or English).
            language: 'ar' or 'en'. Auto-detected if None.

        Returns:
            1-D float32 numpy array at SAMPLE_RATE_TTS (22050 Hz).
        """
        lang = language or detect_language(text)

        if self._check_piper():
            return self._synthesize_piper(text, lang)
        return self._synthesize_espeak(text, lang)

    def _synthesize_piper(self, text: str, lang: str) -> np.ndarray:
        """Synthesize via piper-tts Python API."""
        from piper import PiperVoice  # type: ignore[import]
        import soundfile as sf

        voice_path = self._voice_for(lang)
        if not voice_path.exists():
            logger.warning(f"Piper voice not found: {voice_path} — using espeak fallback")
            return self._synthesize_espeak(text, lang)

        voice = PiperVoice.load(str(voice_path))
        buf = io.BytesIO()
        with sf.SoundFile(buf, mode="w", samplerate=self._sample_rate, channels=1, format="WAV") as f:
            voice.synthesize(text, f)

        buf.seek(0)
        audio, _ = sf.read(buf, dtype="float32")
        return audio.flatten()

    def _synthesize_espeak(self, text: str, lang: str) -> np.ndarray:
        """Fallback: synthesize via espeak-ng binary → WAV → numpy array."""
        import soundfile as sf

        espeak_lang = "ar" if lang == "ar" else "en-us"

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = Path(tmp.name)

        try:
            subprocess.run(
                ["espeak-ng", "-v", espeak_lang, "-w", str(tmp_path), text],
                check=True,
                capture_output=True,
            )
            audio, _ = sf.read(str(tmp_path), dtype="float32")
            return audio.flatten()
        except (subprocess.CalledProcessError, FileNotFoundError) as exc:
            logger.error(f"espeak-ng failed: {exc}")
            return np.zeros(int(0.5 * self._sample_rate), dtype=np.float32)
        finally:
            tmp_path.unlink(missing_ok=True)

    # ------------------------------------------------------------------ #
    # Direct playback (no AudioService needed)
    # ------------------------------------------------------------------ #

    def speak_direct(self, text: str, language: str | None = None) -> None:
        """Play text immediately via spd-say (speech-dispatcher).

        Used when AudioService is unavailable or synthesis returns silence.
        Blocks until playback finishes (-e flag).
        """
        lang = language or detect_language(text)
        spd_lang = "ar" if lang == "ar" else "en"
        try:
            subprocess.run(
                ["spd-say", "-l", spd_lang, "-e", text],
                check=True,
                capture_output=True,
                timeout=30,
            )
        except FileNotFoundError:
            logger.error("spd-say not found — no TTS output")
        except subprocess.TimeoutExpired:
            logger.warning("spd-say timed out")
        except subprocess.CalledProcessError as exc:
            logger.error(f"spd-say failed: {exc}")

    # ------------------------------------------------------------------ #
    # Streaming (sentence-by-sentence for LLM streaming)
    # ------------------------------------------------------------------ #

    def synthesize_sentences(self, text: str, language: str | None = None):
        """Yield audio arrays for each sentence in text.

        Used to pipeline LLM streaming: synthesise each complete sentence
        as soon as it arrives, reducing first-audio latency.

        Args:
            text: Full or partial text containing one or more sentences.
            language: 'ar' or 'en' or None for auto-detect.

        Yields:
            1-D float32 numpy arrays, one per sentence.
        """
        import re

        sentences = re.split(r"(?<=[.!?،؟])\s+", text.strip())
        for sent in sentences:
            sent = sent.strip()
            if sent:
                yield self.synthesize(sent, language=language)
