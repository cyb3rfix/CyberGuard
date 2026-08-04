"""Tests for STT module — all mocked, no model download required."""

from __future__ import annotations

import io
import numpy as np
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch


# ======================================================================
# BaseSTT
# ======================================================================

def test_base_stt_is_abstract():
    from core.stt.base_stt import BaseSTT
    with pytest.raises(TypeError):
        BaseSTT()  # type: ignore[abstract]


# ======================================================================
# OfflineSTT
# ======================================================================

def test_offline_stt_import():
    from core.stt.offline_stt import OfflineSTT
    assert OfflineSTT is not None


def test_offline_stt_not_ready_before_prepare():
    from core.stt.offline_stt import OfflineSTT
    stt = OfflineSTT()
    assert not stt.is_ready


def test_offline_stt_transcribe_raises_if_not_prepared():
    from core.stt.offline_stt import OfflineSTT
    stt = OfflineSTT()
    audio = np.zeros(16000, dtype=np.float32)
    with pytest.raises(RuntimeError, match="prepare"):
        stt.transcribe(audio)


def test_offline_stt_prepare_loads_model(tmp_path):
    from core.stt.offline_stt import OfflineSTT

    mock_model = MagicMock()
    with patch("faster_whisper.WhisperModel", return_value=mock_model):
        stt = OfflineSTT(model_size="base", model_dir=tmp_path)
        stt.prepare()

    assert stt.is_ready


def test_offline_stt_transcribe_returns_text(tmp_path):
    from core.stt.offline_stt import OfflineSTT

    seg1, seg2 = MagicMock(), MagicMock()
    seg1.text = "Hello"
    seg1.no_speech_prob = 0.0
    seg2.text = "World"
    seg2.no_speech_prob = 0.0
    mock_info = MagicMock()
    mock_info.language = "en"

    mock_model = MagicMock()
    mock_model.transcribe.return_value = (iter([seg1, seg2]), mock_info)

    with patch("faster_whisper.WhisperModel", return_value=mock_model):
        stt = OfflineSTT(model_size="base", model_dir=tmp_path)
        stt.prepare()

    audio = np.zeros(16000, dtype=np.float32)
    result = stt.transcribe(audio, language="en")
    assert result == "Hello World"


def test_offline_stt_transcribe_file(tmp_path):
    from core.stt.offline_stt import OfflineSTT

    seg = MagicMock()
    seg.text = "مرحبا"
    mock_info = MagicMock()
    mock_info.language = "ar"

    mock_model = MagicMock()
    mock_model.transcribe.return_value = (iter([seg]), mock_info)

    with patch("faster_whisper.WhisperModel", return_value=mock_model):
        stt = OfflineSTT(model_size="base", model_dir=tmp_path)
        stt.prepare()

    dummy_wav = tmp_path / "test.wav"
    dummy_wav.touch()
    result = stt.transcribe_file(dummy_wav, language="ar")
    assert result == "مرحبا"


# ======================================================================
# OnlineSTT
# ======================================================================

def test_online_stt_import():
    from core.stt.online_stt import OnlineSTT
    assert OnlineSTT is not None


def test_online_stt_not_ready_without_key():
    from core.stt.online_stt import OnlineSTT
    stt = OnlineSTT(api_key="")
    stt.prepare()
    assert not stt.is_ready


def test_online_stt_ready_with_key():
    from core.stt.online_stt import OnlineSTT

    mock_client = MagicMock()
    with patch("groq.Groq", return_value=mock_client):
        stt = OnlineSTT(api_key="gsk_test_key")
        stt.prepare()

    assert stt.is_ready


def test_online_stt_transcribe():
    from core.stt.online_stt import OnlineSTT

    mock_response = MagicMock()
    mock_response.text = "Hello from Groq"

    mock_client = MagicMock()
    mock_client.audio.transcriptions.create.return_value = mock_response

    with patch("groq.Groq", return_value=mock_client):
        stt = OnlineSTT(api_key="gsk_test_key")
        stt.prepare()

    audio = np.zeros(16000, dtype=np.float32)
    with patch("soundfile.write"):
        result = stt.transcribe(audio)

    assert result == "Hello from Groq"


def test_online_stt_raises_if_not_ready():
    from core.stt.online_stt import OnlineSTT
    stt = OnlineSTT(api_key="")
    stt.prepare()
    audio = np.zeros(16000, dtype=np.float32)
    with pytest.raises(RuntimeError):
        stt.transcribe(audio)


# ======================================================================
# STTManager
# ======================================================================

def test_stt_manager_import():
    from core.stt.stt_manager import STTManager
    assert STTManager is not None


def test_stt_manager_invalid_mode():
    from core.stt.stt_manager import STTManager
    mgr = STTManager(mode="offline")
    with pytest.raises(ValueError):
        mgr.mode = "invalid"


def test_stt_manager_offline_mode(tmp_path):
    from core.stt.stt_manager import STTManager

    seg = MagicMock()
    seg.text = "test output"
    seg.no_speech_prob = 0.0
    mock_info = MagicMock()
    mock_info.language = "en"
    mock_model = MagicMock()
    mock_model.transcribe.return_value = (iter([seg]), mock_info)

    with patch("faster_whisper.WhisperModel", return_value=mock_model):
        mgr = STTManager(mode="offline")
        mgr._online._api_key = ""  # force online unavailable so offline is used
        mgr.prepare()

    audio = np.zeros(16000, dtype=np.float32)
    result = mgr.transcribe(audio)
    assert result == "test output"


def test_stt_manager_online_fallback_to_offline(tmp_path):
    """If online STT raises, manager must fall back to offline."""
    from core.stt.stt_manager import STTManager

    seg = MagicMock()
    seg.text = "offline result"
    seg.no_speech_prob = 0.0
    mock_info = MagicMock()
    mock_info.language = "en"
    mock_model = MagicMock()
    mock_model.transcribe.return_value = (iter([seg]), mock_info)

    mock_groq_client = MagicMock()

    with patch("faster_whisper.WhisperModel", return_value=mock_model), \
         patch("groq.Groq", return_value=mock_groq_client):
        mgr = STTManager(mode="online")
        mgr._online._api_key = "gsk_fake"
        mgr.prepare()

    # Make online transcription raise
    mgr._online._client.audio.transcriptions.create.side_effect = Exception("network error")

    audio = np.zeros(16000, dtype=np.float32)
    result = mgr.transcribe(audio)
    assert result == "offline result"
