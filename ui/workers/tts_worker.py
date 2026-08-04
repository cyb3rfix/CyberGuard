"""TTSWorker — persistent QThread that synthesizes and plays speech."""

from __future__ import annotations

import queue

from PySide6.QtCore import QThread, Signal
from utils.logger import logger


class TTSWorker(QThread):
    """Queues text strings and plays each one through the speaker.

    Usage:
        1. Construct with a PiperTTS instance and an AudioService.
        2. Call worker.start() once.
        3. Call worker.speak(text) from any thread to enqueue audio.
        4. Call worker.stop() to shut down gracefully.

    Signals:
        speech_started():  Synthesis/playback begins.
        speech_finished(): Playback complete.
        error(str):        Exception during synthesis or playback.
    """

    speech_started = Signal()
    speech_finished = Signal()
    error = Signal(str)

    _STOP_SENTINEL = None

    def __init__(self, tts, audio_service=None, parent=None) -> None:
        super().__init__(parent)
        self._tts = tts
        self._audio = audio_service  # may be None — falls back to speak_direct
        self._queue: queue.SimpleQueue = queue.SimpleQueue()
        self._running = True

    # ------------------------------------------------------------------ #
    # Public API (call from any thread)
    # ------------------------------------------------------------------ #

    def speak(self, text: str) -> None:
        """Enqueue text for synthesis and playback."""
        if text.strip():
            logger.info(f"TTSWorker.speak() queued: {text[:60]!r}")
            self._queue.put(text)

    def stop(self) -> None:
        self._queue.put(self._STOP_SENTINEL)

    # ------------------------------------------------------------------ #
    # QThread entry point
    # ------------------------------------------------------------------ #

    def run(self) -> None:
        while self._running:
            try:
                text = self._queue.get(timeout=0.1)
            except queue.Empty:
                continue

            if text is self._STOP_SENTINEL:
                self._running = False
                break

            self.speech_started.emit()
            try:
                self._play(text)
            except Exception as exc:
                self.error.emit(str(exc))
            finally:
                # Always re-enable PTT button even if synthesis/playback failed
                self.speech_finished.emit()

    def _play(self, text: str) -> None:
        """Synthesize and play text; falls back to spd-say if audio unavailable."""
        logger.info(f"TTSWorker._play() audio_service={self._audio is not None}")
        if self._audio is not None:
            audio = self._tts.synthesize(text)  # let exceptions propagate → error signal
            logger.info(f"TTSWorker: synthesized {len(audio)} samples @ {self._tts._sample_rate}Hz")
            if audio.any():
                logger.info("TTSWorker: calling audio.play()")
                self._audio.play(audio, sample_rate=self._tts._sample_rate)
                logger.info("TTSWorker: playback complete")
                return
            logger.warning("TTSWorker: synthesize() returned silence")
        self._tts.speak_direct(text)
