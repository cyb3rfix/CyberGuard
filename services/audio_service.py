"""Audio recording and playback service."""

from __future__ import annotations

import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Optional

import numpy as np

from config import settings
from utils.logger import logger
from utils.platform_utils import (
    discover_audio_devices,
    get_recommended_mic_index,
    get_recommended_speaker_index,
)


class AudioService:
    """Manages microphone recording and speaker playback.

    Records at the device's native sample rate and resamples to SAMPLE_RATE_STT
    before returning audio, so USB cards that only support 44100/48000 Hz work
    correctly with Whisper (which expects 16000 Hz).
    """

    def __init__(
        self,
        mic_device: Optional[int] = None,
        speaker_device: Optional[int] = None,
        sample_rate_stt: int = settings.SAMPLE_RATE_STT,
        sample_rate_tts: int = settings.SAMPLE_RATE_TTS,
    ) -> None:
        self._mic_device = mic_device if mic_device is not None else get_recommended_mic_index()
        # Speaker: use USB card explicitly (same physical card as mic but no
        # simultaneous use — TTS always plays after recording has stopped).
        # device=None maps to ALSA "default" which may route to HDMI, not USB.
        self._speaker_device = (
            speaker_device if speaker_device is not None else self._mic_device
        )
        self._sample_rate_stt = sample_rate_stt
        self._sample_rate_tts = sample_rate_tts
        self._lock = threading.Lock()
        self._recording = False
        self._stream = None
        self._frames: list[np.ndarray] = []
        self._capture_rate: int = sample_rate_stt  # updated lazily
        self._rec_proc: Optional[subprocess.Popen] = None
        self._rec_tmpfile: Optional[str] = None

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
        return discover_audio_devices()

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    def _resolve_mic_device(self, sd) -> int:
        """Return a valid mic device index, re-detecting if needed."""
        if self._mic_device is not None:
            return self._mic_device
        detected = get_recommended_mic_index()
        if detected is not None:
            self._mic_device = detected
            logger.info(f"AudioService: mic device resolved lazily to {detected}")
            return detected
        default = sd.default.device[0]
        if isinstance(default, int) and default >= 0:
            logger.info(f"AudioService: using sounddevice default mic ({default})")
            return default
        raise RuntimeError(
            "No valid microphone device found. "
            "Connect a USB sound card and restart the application."
        )

    def _resolve_speaker_device(self, sd) -> Optional[int]:
        """Return a valid speaker device index, re-detecting if needed."""
        if self._speaker_device is not None:
            return self._speaker_device
        # Prefer same USB card as mic (already resolved by prior recording call)
        if self._mic_device is not None:
            self._speaker_device = self._mic_device
            logger.info(f"AudioService: speaker resolved from mic device ({self._mic_device})")
            return self._speaker_device
        detected = get_recommended_speaker_index()
        if detected is not None:
            self._speaker_device = detected
            logger.info(f"AudioService: speaker resolved lazily to {detected}")
            return detected
        return None  # sounddevice will use its default

    def _native_rate(self, sd, device: int) -> int:
        """Query an input device's default (native) sample rate."""
        try:
            info = sd.query_devices(device)
            native = int(info["default_samplerate"])
            if native < 8000:
                return self._sample_rate_stt
            logger.debug(f"Device {device} native rate: {native} Hz")
            return native
        except Exception as exc:
            logger.warning(f"Could not query native rate for device {device}: {exc}")
            return self._sample_rate_stt

    def _output_native_rate(self, sd, device: Optional[int] = None) -> int:
        """Query the output device's native sample rate."""
        try:
            dev = device if device is not None else self._speaker_device
            if dev is None or dev < 0:
                return self._sample_rate_tts
            info = sd.query_devices(dev)
            native = int(info["default_samplerate"])
            return native if native >= 8000 else self._sample_rate_tts
        except Exception:
            return self._sample_rate_tts

    @staticmethod
    def _resample(audio: np.ndarray, from_rate: int, to_rate: int) -> np.ndarray:
        """Resample a 1-D float32 array from from_rate to to_rate."""
        if from_rate == to_rate:
            return audio
        from scipy.signal import resample_poly
        import math
        gcd = math.gcd(from_rate, to_rate)
        up = to_rate // gcd
        down = from_rate // gcd
        return resample_poly(audio, up, down).astype(np.float32)

    @staticmethod
    def _normalize(audio: np.ndarray, target_rms: float = 0.15) -> np.ndarray:
        """Amplify audio to a target RMS level (~-16 dBFS).

        Skips normalization only for truly silent signals (RMS < 0.0002)
        to handle USB mics with AGC that can reduce levels to -45 dBFS.
        Cap is raised to 20× (+26 dB) to recover from extreme AGC reduction.
        """
        rms = float(np.sqrt(np.mean(audio ** 2)))
        if rms < 0.0002:
            return audio
        gain = min(target_rms / rms, 20.0)  # cap at +26 dB
        normalized = np.clip(audio * gain, -1.0, 1.0).astype(np.float32)
        logger.debug(f"Audio normalized: {20*np.log10(rms+1e-10):.1f} → "
                     f"{20*np.log10(float(np.sqrt(np.mean(normalized**2)))+1e-10):.1f} dBFS (gain={gain:.1f}x)")
        return normalized

    # ------------------------------------------------------------------ #
    # Blocking record
    # ------------------------------------------------------------------ #

    def record(self, duration: float) -> np.ndarray:
        """Record audio for a fixed duration and return 16 kHz samples."""
        import sounddevice as sd

        device = self._resolve_mic_device(sd)
        native = self._native_rate(sd, device)
        logger.debug(f"Recording {duration}s from device={device} @ {native} Hz")
        with self._lock:
            data = sd.rec(
                int(duration * native),
                samplerate=native,
                channels=1,
                dtype="float32",
                device=device,
            )
            sd.wait()
        resampled = self._resample(data.flatten(), native, self._sample_rate_stt)
        return self._normalize(resampled)

    # ------------------------------------------------------------------ #
    # Push-to-talk (non-blocking stream)
    # ------------------------------------------------------------------ #

    def _alsa_card(self) -> str:
        """Return the ALSA hw identifier for the mic device."""
        import sounddevice as sd
        try:
            dev = self._resolve_mic_device(sd)
            info = sd.query_devices(dev)
            name = info.get("name", "")
            # e.g. "USB PnP Sound Device: Audio (hw:2,0)" → "hw:2,0"
            if "(hw:" in name:
                return name.split("(")[1].rstrip(")")
        except Exception:
            pass
        return "hw:2,0"

    def start_recording(self) -> None:
        """Begin recording via arecord (separate process, no PortAudio overflow)."""
        with self._lock:
            if self._recording:
                logger.warning("start_recording called while already recording")
                return
            card = self._alsa_card()
            self._rec_tmpfile = tempfile.mktemp(suffix=".wav")
            self._capture_rate = 44100
            cmd = [
                "arecord",
                "-D", f"plughw:{card.split(':')[1].split(',')[0]},0",
                "-f", "S16_LE",
                "-r", str(self._capture_rate),
                "-c", "1",
                self._rec_tmpfile,
            ]
            self._rec_proc = subprocess.Popen(
                cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            self._recording = True
            logger.debug(f"arecord started — card={card}, rate={self._capture_rate}, file={self._rec_tmpfile}")

    def stop_recording(self) -> np.ndarray:
        """Stop arecord and return normalised 16 kHz samples."""
        with self._lock:
            if not self._recording:
                logger.warning("stop_recording called while not recording")
                return np.array([], dtype="float32")
            self._recording = False
            if self._rec_proc:
                self._rec_proc.terminate()
                self._rec_proc.wait()
                self._rec_proc = None

        if not self._rec_tmpfile or not Path(self._rec_tmpfile).exists():
            return np.array([], dtype="float32")

        try:
            import soundfile as sf
            audio, sr = sf.read(self._rec_tmpfile, dtype="float32")
            Path(self._rec_tmpfile).unlink(missing_ok=True)
            self._rec_tmpfile = None
            audio = audio.flatten()
            if len(audio) > 0:
                raw_rms = float(np.sqrt(np.mean(audio ** 2)))
                raw_peak = float(np.max(np.abs(audio)))
                logger.info(
                    f"Push-to-talk stopped — {len(audio)} samples @ {sr} Hz "
                    f"({len(audio)/sr:.2f}s) RAW rms={20*np.log10(raw_rms+1e-10):.1f}dBFS "
                    f"peak={raw_peak:.3f}"
                )
                # Warn when the raw capture is essentially silence — helps
                # diagnose a dead/disconnected mic vs. an STT problem.
                if raw_rms < 0.002:  # < -54 dBFS
                    logger.warning(
                        "Microphone captured near-silence — check the mic is "
                        "plugged into the correct jack and not muted"
                    )
            else:
                logger.info(
                    f"Push-to-talk stopped — {len(audio)} samples @ {sr} Hz "
                    f"({len(audio)/sr:.2f}s)"
                )
            resampled = self._resample(audio, sr, self._sample_rate_stt)
            return self._normalize(resampled)
        except Exception as exc:
            logger.error(f"stop_recording: failed to read WAV: {exc}")
            return np.array([], dtype="float32")

    # ------------------------------------------------------------------ #
    # Playback
    # ------------------------------------------------------------------ #

    def play(self, audio: np.ndarray, sample_rate: Optional[int] = None) -> None:
        """Play a numpy audio array through the speaker.

        Resamples to the output device's native rate if needed
        (e.g. USB cards that only accept 44100/48000 Hz).
        """
        import sounddevice as sd

        speaker = self._resolve_speaker_device(sd)
        rate = sample_rate or self._sample_rate_tts
        native = self._output_native_rate(sd, speaker)
        if native != rate:
            audio = self._resample(audio, rate, native)
            rate = native
        duration = len(audio) / rate
        logger.info(f"Playing {len(audio)} samples @ {rate}Hz on device={speaker} ({duration:.1f}s)")
        sd.play(audio, samplerate=rate, device=speaker)
        # Wait with timeout to avoid hanging if device stalls
        import threading
        done = threading.Event()
        def _waiter():
            sd.wait()
            done.set()
        threading.Thread(target=_waiter, daemon=True).start()
        if not done.wait(timeout=duration + 10.0):
            sd.stop()
            logger.warning("AudioService.play(): playback timed out — stopped")
        else:
            logger.info("AudioService.play(): playback complete")

    def play_file(self, path: Path) -> None:
        """Play an audio file (WAV/FLAC/OGG) through the speaker."""
        import soundfile as sf

        audio, rate = sf.read(str(path), dtype="float32")
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        self.play(audio, sample_rate=rate)

    def save_wav(self, audio: np.ndarray, path: Path) -> None:
        """Save a float32 audio array as a WAV file at SAMPLE_RATE_STT."""
        import soundfile as sf

        path.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(path), audio, self._sample_rate_stt)
        logger.debug(f"Saved WAV to {path}")
