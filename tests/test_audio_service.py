"""Tests for AudioService — hardware-independent where possible."""

import numpy as np
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock


# ------------------------------------------------------------------ #
# Fixtures
# ------------------------------------------------------------------ #

@pytest.fixture
def audio_service():
    from services.audio_service import AudioService
    return AudioService()


# ------------------------------------------------------------------ #
# Import / instantiation
# ------------------------------------------------------------------ #

def test_import():
    from services.audio_service import AudioService
    assert AudioService is not None


def test_instantiation(audio_service):
    from services.audio_service import AudioService
    assert isinstance(audio_service, AudioService)


# ------------------------------------------------------------------ #
# Device discovery
# ------------------------------------------------------------------ #

def test_list_devices_returns_dict(audio_service):
    devices = audio_service.list_devices()
    assert isinstance(devices, dict)
    assert "input_devices" in devices
    assert "output_devices" in devices


# ------------------------------------------------------------------ #
# Record (mocked sounddevice)
# ------------------------------------------------------------------ #

def _make_mock_sd(fake_audio: np.ndarray) -> MagicMock:
    """Return a sounddevice mock with device index 0 and native rate 16000."""
    mock_sd = MagicMock()
    mock_sd.rec.return_value = fake_audio
    mock_sd.default.device = [0, 0]
    mock_sd.query_devices.return_value = {
        "default_samplerate": 16000,
        "name": "Mock Audio Device",
    }
    return mock_sd


def test_record_returns_float32_array(audio_service):
    fake_audio = np.zeros((16000, 1), dtype="float32")
    mock_sd = _make_mock_sd(fake_audio)
    with patch.dict("sys.modules", {"sounddevice": mock_sd}):
        result = audio_service.record(1.0)
    assert isinstance(result, np.ndarray)
    assert result.dtype == np.float32
    assert result.ndim == 1
    assert len(result) == 16000


def test_record_correct_length(audio_service):
    """2-second record at 16000 Hz → 32000 samples."""
    fake_audio = np.zeros((32000, 1), dtype="float32")
    mock_sd = _make_mock_sd(fake_audio)
    with patch.dict("sys.modules", {"sounddevice": mock_sd}):
        result = audio_service.record(2.0)
    assert len(result) == 32000


# ------------------------------------------------------------------ #
# Push-to-talk (mocked stream)
# ------------------------------------------------------------------ #

def test_push_to_talk_lifecycle(audio_service, tmp_path):
    """start_recording → stop_recording returns float32 array via arecord mock."""
    import subprocess

    # Fake WAV: 1600 samples at 16000 Hz (0.1 s)
    fake_audio = np.ones(1600, dtype="float32") * 0.1
    fake_wav = tmp_path / "fake_rec.wav"

    import soundfile as sf
    sf.write(str(fake_wav), fake_audio, 16000)

    mock_proc = MagicMock()

    def fake_popen(cmd, **kwargs):
        # Copy the fake WAV to the temp path arecord would write
        import shutil
        dest = cmd[-1]  # last arg is the output file path
        shutil.copy(str(fake_wav), dest)
        return mock_proc

    with patch("services.audio_service.subprocess.Popen", side_effect=fake_popen):
        # Also mock sounddevice for _alsa_card()
        mock_sd = MagicMock()
        mock_sd.query_devices.return_value = {"name": "USB PnP (hw:2,0)"}
        mock_sd.default.device = [0, 0]
        with patch.dict("sys.modules", {"sounddevice": mock_sd}):
            audio_service.start_recording()
            assert audio_service._recording is True

            result = audio_service.stop_recording()

    assert isinstance(result, np.ndarray)
    assert result.dtype == np.float32
    assert len(result) > 0
    assert audio_service._recording is False


def test_stop_recording_without_start_returns_empty(audio_service):
    result = audio_service.stop_recording()
    assert isinstance(result, np.ndarray)
    assert len(result) == 0


# ------------------------------------------------------------------ #
# Playback (mocked sounddevice)
# ------------------------------------------------------------------ #

def test_play_calls_sd_play(audio_service):
    audio = np.zeros(22050, dtype="float32")
    mock_sd = MagicMock()
    with patch.dict("sys.modules", {"sounddevice": mock_sd}):
        audio_service.play(audio, sample_rate=22050)
    mock_sd.play.assert_called_once()


# ------------------------------------------------------------------ #
# Save / load WAV
# ------------------------------------------------------------------ #

def test_save_wav_creates_file(audio_service, tmp_path):
    audio = np.random.randn(16000).astype("float32")
    out = tmp_path / "test_audio.wav"
    audio_service.save_wav(audio, out)
    assert out.exists()
    assert out.stat().st_size > 0


def test_play_file_calls_play(audio_service, tmp_path):
    import soundfile as sf

    audio = np.zeros(22050, dtype="float32")
    wav_path = tmp_path / "test.wav"
    sf.write(str(wav_path), audio, 22050)

    with patch.object(audio_service, "play") as mock_play:
        audio_service.play_file(wav_path)
    mock_play.assert_called_once()
