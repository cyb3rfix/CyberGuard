"""TTSWorker — persistent QThread that synthesizes and plays speech."""

from __future__ import annotations

import queue

from PySide6.QtCore import QThread, Signal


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
                if text is self._STOP_SENTINEL:
                    self._running = False
                    break
                self.speech_started.emit()
                self._play(text)
                self.speech_finished.emit()
            except queue.Empty:
                continue
            except Exception as exc:
                self.error.emit(str(exc))

    def _play(self, text: str) -> None:
        """Synthesize and play text; falls back to spd-say if audio unavailable."""
        if self._audio is not None:
            audio = self._tts.synthesize(text)  # let exceptions propagate → error signal
            if audio.any():
                try:
                    self._audio.play(audio, sample_rate=self._tts._sample_rate)
                    return
                except Exception:
                    pass  # audio playback failed — fall through to speak_direct
        self._tts.speak_direct(text)
