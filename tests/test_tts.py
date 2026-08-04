"""Tests for PiperTTS and TTSWorker — all mocked, no voice files required."""

from __future__ import annotations

import numpy as np
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch


@pytest.fixture(scope="session", autouse=True)
def qt_app():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


# ======================================================================
# Import
# ======================================================================

def test_piper_tts_import():
    from core.tts.piper_tts import PiperTTS
    assert PiperTTS is not None


# ======================================================================
# Language detection integration
# ======================================================================

def test_synthesize_detects_arabic():
    from core.tts.piper_tts import PiperTTS

    tts = PiperTTS()
    tts._piper_available = False  # force espeak path

    with patch.object(tts, "_synthesize_espeak", return_value=np.zeros(100, dtype=np.float32)) as mock_esp:
        tts.synthesize("مرحبا بالعالم")
    mock_esp.assert_called_once_with("مرحبا بالعالم", "ar")


def test_synthesize_detects_english():
    from core.tts.piper_tts import PiperTTS

    tts = PiperTTS()
    tts._piper_available = False

    with patch.object(tts, "_synthesize_espeak", return_value=np.zeros(100, dtype=np.float32)) as mock_esp:
        tts.synthesize("Hello world")
    mock_esp.assert_called_once_with("Hello world", "en")


def test_synthesize_language_override():
    from core.tts.piper_tts import PiperTTS

    tts = PiperTTS()
    tts._piper_available = False

    with patch.object(tts, "_synthesize_espeak", return_value=np.zeros(100, dtype=np.float32)) as mock_esp:
        tts.synthesize("Hello world", language="ar")
    mock_esp.assert_called_once_with("Hello world", "ar")


# ======================================================================
# Piper path (mocked PiperVoice)
# ======================================================================

def test_synthesize_piper_called_when_available(tmp_path):
    from core.tts.piper_tts import PiperTTS
    import soundfile as sf

    # Create dummy voice files
    voice_ar = tmp_path / "ar_JO-kareem-medium.onnx"
    voice_en = tmp_path / "en_US-amy-medium.onnx"
    voice_ar.touch()
    voice_en.touch()

    audio_data = np.zeros(22050, dtype=np.float32)

    # AudioChunk mock — only audio_float_array is used
    fake_chunk = MagicMock()
    fake_chunk.audio_float_array = audio_data

    mock_voice = MagicMock()
    mock_voice.synthesize.return_value = [fake_chunk]

    mock_piper = MagicMock()
    mock_piper.PiperVoice.load.return_value = mock_voice

    tts = PiperTTS(voice_ar=voice_ar, voice_en=voice_en)

    with patch.dict("sys.modules", {"piper": mock_piper}):
        tts._piper_available = None  # reset cache
        result = tts.synthesize("Hello", language="en")

    assert isinstance(result, np.ndarray)
    assert result.dtype == np.float32
    assert result.shape == (22050,)


def test_piper_falls_back_to_espeak_if_voice_missing(tmp_path):
    from core.tts.piper_tts import PiperTTS

    # Voice files do NOT exist
    tts = PiperTTS(
        voice_ar=tmp_path / "missing_ar.onnx",
        voice_en=tmp_path / "missing_en.onnx",
    )
    tts._piper_available = True

    fallback_audio = np.ones(100, dtype=np.float32)
    with patch.object(tts, "_synthesize_espeak", return_value=fallback_audio) as mock_esp:
        result = tts._synthesize_piper("Hello", "en")

    mock_esp.assert_called_once()
    np.testing.assert_array_equal(result, fallback_audio)


# ======================================================================
# espeak-ng fallback
# ======================================================================

def test_synthesize_espeak_returns_array(tmp_path):
    from core.tts.piper_tts import PiperTTS
    import soundfile as sf

    tts = PiperTTS()

    fake_audio = np.zeros(22050, dtype=np.float32)
    wav_path = tmp_path / "out.wav"
    sf.write(str(wav_path), fake_audio, 22050)

    def fake_run(cmd, **kwargs):
        sf.write(str(cmd[4]), fake_audio, 22050)
        return MagicMock(returncode=0)

    with patch("subprocess.run", side_effect=fake_run), \
         patch("tempfile.NamedTemporaryFile") as mock_tmp:
        mock_tmp.return_value.__enter__.return_value.name = str(wav_path)
        result = tts._synthesize_espeak("Hello", "en")

    assert isinstance(result, np.ndarray)
    assert result.dtype == np.float32


def test_synthesize_espeak_returns_silence_on_failure():
    from core.tts.piper_tts import PiperTTS
    import subprocess

    tts = PiperTTS()

    with patch("subprocess.run", side_effect=FileNotFoundError("espeak-ng not found")):
        result = tts._synthesize_espeak("Hello", "en")

    assert isinstance(result, np.ndarray)
    assert len(result) > 0  # silence buffer, not empty


# ======================================================================
# Sentence streaming
# ======================================================================

def test_synthesize_sentences_yields_per_sentence():
    from core.tts.piper_tts import PiperTTS

    tts = PiperTTS()
    tts._piper_available = False

    call_count = 0

    def fake_synth(text, language=None):
        nonlocal call_count
        call_count += 1
        return np.zeros(100, dtype=np.float32)

    with patch.object(tts, "synthesize", side_effect=fake_synth):
        results = list(tts.synthesize_sentences("Hello world. How are you? I am fine."))

    assert call_count == 3
    assert all(isinstance(r, np.ndarray) for r in results)


def test_synthesize_sentences_single_sentence():
    from core.tts.piper_tts import PiperTTS

    tts = PiperTTS()

    with patch.object(tts, "synthesize", return_value=np.zeros(100, dtype=np.float32)) as mock_synth:
        results = list(tts.synthesize_sentences("Hello"))

    assert len(results) == 1
    mock_synth.assert_called_once()


# ======================================================================
# speak_direct (spd-say fallback)
# ======================================================================

def test_speak_direct_calls_spd_say_arabic():
    from core.tts.piper_tts import PiperTTS

    tts = PiperTTS()
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0)
        tts.speak_direct("أنا أستمع")

    mock_run.assert_called_once()
    cmd = mock_run.call_args[0][0]
    assert "spd-say" in cmd[0]
    assert "-l" in cmd
    assert "ar" in cmd


def test_speak_direct_calls_spd_say_english():
    from core.tts.piper_tts import PiperTTS

    tts = PiperTTS()
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0)
        tts.speak_direct("I am listening", language="en")

    cmd = mock_run.call_args[0][0]
    assert "en" in cmd


def test_speak_direct_silent_on_missing_spd_say():
    from core.tts.piper_tts import PiperTTS

    tts = PiperTTS()
    with patch("subprocess.run", side_effect=FileNotFoundError("spd-say not found")):
        tts.speak_direct("test")  # must not raise


# ======================================================================
# TTSWorker with audio=None (spd-say path)
# ======================================================================

def test_tts_worker_no_audio_uses_speak_direct(qt_app):
    from ui.workers.tts_worker import TTSWorker
    from core.tts.piper_tts import PiperTTS

    tts = PiperTTS()
    worker = TTSWorker(tts, audio_service=None)

    spoken = []
    with patch.object(tts, "speak_direct", side_effect=lambda t, **kw: spoken.append(t)):
        worker.start()
        worker.speak("أنا أستمع")
        worker.stop()
        worker.wait(3000)
        qt_app.processEvents()

    assert spoken == ["أنا أستمع"]


def test_tts_worker_audio_ok_uses_play(qt_app):
    from ui.workers.tts_worker import TTSWorker
    from core.tts.piper_tts import PiperTTS

    tts = PiperTTS()
    mock_audio = MagicMock()
    # synthesize returns non-silent audio
    with patch.object(tts, "synthesize", return_value=np.ones(100, dtype=np.float32)), \
         patch.object(tts, "speak_direct") as mock_direct:
        worker = TTSWorker(tts, audio_service=mock_audio)
        worker.start()
        worker.speak("hello")
        worker.stop()
        worker.wait(3000)
        qt_app.processEvents()

    mock_audio.play.assert_called_once()
    mock_direct.assert_not_called()


def test_tts_worker_falls_back_when_silence(qt_app):
    from ui.workers.tts_worker import TTSWorker
    from core.tts.piper_tts import PiperTTS

    tts = PiperTTS()
    mock_audio = MagicMock()
    spoken = []
    # synthesize returns all-zeros (silence)
    with patch.object(tts, "synthesize", return_value=np.zeros(100, dtype=np.float32)), \
         patch.object(tts, "speak_direct", side_effect=lambda t, **kw: spoken.append(t)):
        worker = TTSWorker(tts, audio_service=mock_audio)
        worker.start()
        worker.speak("test silence fallback")
        worker.stop()
        worker.wait(3000)
        qt_app.processEvents()

    mock_audio.play.assert_not_called()
    assert spoken == ["test silence fallback"]
