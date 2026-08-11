"""VoiceWorker — persistent QThread for push-to-talk recording + STT transcription."""

from __future__ import annotations

import queue

from PySide6.QtCore import QThread, Signal


class VoiceWorker(QThread):
    """Manages push-to-talk lifecycle and off-loads STT to a background thread.

    Usage pattern:
        1. Connect chat_screen.voice_pressed  → worker.start_capture()
        2. Connect chat_screen.voice_released → worker.stop_capture()
        3. Connect worker.transcription_ready → handle the text result.

    start_capture() / stop_capture() are safe to call from the GUI thread —
    they interact with AudioService directly (fast, non-blocking) and push
    the audio into a queue for the worker thread to transcribe.

    Signals:
        transcription_ready(str): Transcribed text (non-empty).
        recording_started():      Microphone is now open.
        recording_stopped():      Microphone closed; transcription in progress.
        error(str):               STT exception.
    """

    transcription_ready = Signal(str)
    recording_started = Signal()
    recording_stopped = Signal()
    no_speech_detected = Signal()  # fired when a >=0.5s recording produced no text
    error = Signal(str)

    _STOP_SENTINEL = None

    def __init__(self, audio_service, stt_manager, language: str | None = None, parent=None) -> None:
        super().__init__(parent)
        self._audio = audio_service
        self._stt = stt_manager
        self._language = language  # None = auto-detect spoken language
        self._queue: queue.SimpleQueue = queue.SimpleQueue()
        self._running = True

    # ------------------------------------------------------------------ #
    # PTT control — call from GUI thread
    # ------------------------------------------------------------------ #

    def start_capture(self) -> None:
        """Open the microphone stream (push-to-talk pressed)."""
        self._audio.start_recording()
        self.recording_started.emit()

    def stop_capture(self) -> None:
        """Close the stream, collect audio, queue for transcription."""
        import numpy as np

        audio = self._audio.stop_recording()
        self.recording_stopped.emit()
        # Ignore clips shorter than 0.5 s — too short for reliable language detection
        if len(audio) >= 8000:
            self._queue.put(audio)

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def stop(self) -> None:
        # Enqueue the sentinel only — do NOT set _running = False here.
        # If stop() is called before run() starts, the sentinel will still be
        # in the queue so run() drains it before exiting.  Setting _running =
        # False here would make run() skip the loop body entirely and leave
        # any pending audio unprocessed.
        self._queue.put(self._STOP_SENTINEL)

    # ------------------------------------------------------------------ #
    # QThread entry point
    # ------------------------------------------------------------------ #

    def run(self) -> None:
        while self._running:
            try:
                audio = self._queue.get(timeout=0.1)
                if audio is self._STOP_SENTINEL:
                    self._running = False
                    break
                text = self._stt.transcribe(audio, language=None)
                if text.strip():
                    self.transcription_ready.emit(text)
                else:
                    # Long-enough recording produced no text — mic is silent
                    # or Whisper only found hallucinations. Tell the user.
                    self.no_speech_detected.emit()
            except queue.Empty:
                continue
            except Exception as exc:
                self.error.emit(str(exc))
