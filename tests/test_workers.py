"""Tests for QThread workers (ChatWorker, FaceWorker, VoiceWorker).

All services are mocked — no real hardware, STT, or LLM required.
Runs headless via offscreen Qt platform.

Signal delivery notes
---------------------
Signals emitted from a QThread to the main thread use QueuedConnection by
default.  worker.wait() blocks the main thread, so the queued signals are not
delivered until processEvents() is called afterwards.  Every test that checks
signal reception calls qt_app.processEvents() after wait().
"""

from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import queue
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from PySide6.QtCore import QThread


@pytest.fixture(scope="session", autouse=True)
def qt_app():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


# ===================================================================
# ChatWorker
# ===================================================================

def test_chat_worker_imports():
    from ui.workers.chat_worker import ChatWorker
    assert ChatWorker is not None


def test_chat_worker_streams_tokens(qt_app):
    from ui.workers.chat_worker import ChatWorker

    service = MagicMock()
    service.chat.return_value = iter(["Cyber", "Guard", " rocks"])

    tokens = []
    worker = ChatWorker(service, "hello")
    worker.token_ready.connect(lambda t: tokens.append(t))
    worker.start()
    worker.wait(3000)
    qt_app.processEvents()

    assert tokens == ["Cyber", "Guard", " rocks"]


def test_chat_worker_emits_done(qt_app):
    from ui.workers.chat_worker import ChatWorker

    service = MagicMock()
    service.chat.return_value = iter([])

    fired = []
    worker = ChatWorker(service, "hi")
    worker.done.connect(lambda: fired.append(True))
    worker.start()
    worker.wait(3000)
    qt_app.processEvents()

    assert len(fired) == 1


def test_chat_worker_error_on_exception(qt_app):
    from ui.workers.chat_worker import ChatWorker

    service = MagicMock()
    service.chat.side_effect = RuntimeError("LLM offline")

    errors = []
    done_fired = []
    worker = ChatWorker(service, "boom")
    worker.error.connect(lambda msg: errors.append(msg))
    worker.done.connect(lambda: done_fired.append(True))
    worker.start()
    worker.wait(3000)
    qt_app.processEvents()

    assert len(errors) == 1
    assert "LLM offline" in errors[0]
    assert len(done_fired) == 1  # done always fires


# ===================================================================
# FaceWorker
# ===================================================================

def test_face_worker_imports():
    from ui.workers.face_worker import FaceWorker
    assert FaceWorker is not None


def test_face_worker_default_mode():
    from ui.workers.face_worker import FaceWorker

    worker = FaceWorker(MagicMock(), MagicMock(), MagicMock(), MagicMock())
    assert worker._mode == FaceWorker.MODE_LOGIN
    worker.stop()


def test_face_worker_set_mode():
    from ui.workers.face_worker import FaceWorker

    worker = FaceWorker(MagicMock(), MagicMock(), MagicMock(), MagicMock())
    worker.set_mode(FaceWorker.MODE_REGISTER)
    assert worker._mode == FaceWorker.MODE_REGISTER
    worker.stop()


def test_face_worker_request_capture_sets_flag():
    from ui.workers.face_worker import FaceWorker

    worker = FaceWorker(MagicMock(), MagicMock(), MagicMock(), MagicMock())
    assert not worker._capture_requested.is_set()
    worker.request_capture()
    assert worker._capture_requested.is_set()
    worker.stop()


def test_face_worker_stop_exits_run_loop(qt_app):
    from ui.workers.face_worker import FaceWorker

    camera = MagicMock()
    camera.read_frame.return_value = None  # → msleep(30) each iteration

    worker = FaceWorker(camera, MagicMock(), MagicMock(), MagicMock())
    worker.start()
    # Give run() time to enter the loop
    QThread.msleep(100)
    worker.stop()
    stopped = worker.wait(3000)
    assert stopped, "FaceWorker did not stop within timeout"
    assert not worker.isRunning()


def test_face_worker_save_face_calls_database():
    from ui.workers.face_worker import FaceWorker

    db = MagicMock()
    worker = FaceWorker(MagicMock(), MagicMock(), MagicMock(), db)
    embs = [np.random.randn(512).astype(np.float32) for _ in range(3)]
    embs = [e / np.linalg.norm(e) for e in embs]

    worker.save_face("Alice", embs)
    worker.stop()

    db.add.assert_called_once()
    name_arg, emb_arg = db.add.call_args[0]
    assert name_arg == "Alice"
    assert emb_arg.shape == (512,)


# ===================================================================
# VoiceWorker
# ===================================================================

def test_voice_worker_imports():
    from ui.workers.voice_worker import VoiceWorker
    assert VoiceWorker is not None


def test_voice_worker_start_capture_calls_audio(qt_app):
    from ui.workers.voice_worker import VoiceWorker

    audio = MagicMock()
    worker = VoiceWorker(audio, MagicMock())

    fired = []
    worker.recording_started.connect(lambda: fired.append(True))
    worker.start_capture()
    worker.stop()

    audio.start_recording.assert_called_once()
    assert len(fired) == 1


def test_voice_worker_stop_capture_queues_audio(qt_app):
    from ui.workers.voice_worker import VoiceWorker

    audio = MagicMock()
    audio.stop_recording.return_value = np.ones(16000, dtype=np.float32)
    worker = VoiceWorker(audio, MagicMock())

    fired = []
    worker.recording_stopped.connect(lambda: fired.append(True))
    worker.stop_capture()
    worker.stop()

    audio.stop_recording.assert_called_once()
    assert len(fired) == 1
    # Audio was queued for transcription (None sentinel also present but audio comes first)
    assert not worker._queue.empty()


def test_voice_worker_transcribes_and_emits(qt_app):
    from ui.workers.voice_worker import VoiceWorker

    stt = MagicMock()
    stt.transcribe.return_value = "مرحباً"

    audio = MagicMock()
    audio.stop_recording.return_value = np.ones(16000, dtype=np.float32)

    received = []
    worker = VoiceWorker(audio, stt, language="ar")
    worker.transcription_ready.connect(lambda t: received.append(t))
    worker.start()

    worker.stop_capture()  # queues audio
    worker.stop()          # queues sentinel
    worker.wait(3000)
    qt_app.processEvents()

    assert "مرحباً" in received


def test_voice_worker_stop_exits_run_loop(qt_app):
    from ui.workers.voice_worker import VoiceWorker

    worker = VoiceWorker(MagicMock(), MagicMock())
    worker.start()
    QThread.msleep(50)
    worker.stop()
    stopped = worker.wait(3000)
    assert stopped, "VoiceWorker did not stop within timeout"
    assert not worker.isRunning()


# ===================================================================
# MainWindow + worker injection (smoke tests, no running threads)
# ===================================================================

def test_main_window_set_conversation_service(qt_app):
    """set_conversation_service() stores the service reference."""
    from ui.main_window import MainWindow

    win = MainWindow()
    service = MagicMock()
    win.set_conversation_service(service)
    assert win._chat_service is service
    win.close()


def test_main_window_set_face_worker_stores_reference(qt_app):
    """set_face_worker() stores the worker and wires its signals."""
    from ui.main_window import MainWindow
    from ui.workers.face_worker import FaceWorker

    win = MainWindow()
    worker = FaceWorker(MagicMock(), MagicMock(), MagicMock(), MagicMock())
    win.set_face_worker(worker)

    assert win._face_worker is worker
    worker.stop()
    win.close()


def test_main_window_send_message_creates_chat_worker(qt_app):
    """_on_send_message() instantiates ChatWorker with the right args."""
    from ui.main_window import MainWindow

    win = MainWindow()
    service = MagicMock()
    service.chat.return_value = iter([])
    win.set_conversation_service(service)
    win._login.login_success.emit("Bob")

    with patch("ui.workers.chat_worker.ChatWorker") as MockCW:
        mock_worker = MagicMock()
        mock_worker.token_ready = MagicMock()
        mock_worker.done = MagicMock()
        mock_worker.error = MagicMock()
        MockCW.return_value = mock_worker

        win._chat._text_input.setText("hello")
        win._chat._send_btn.click()
        qt_app.processEvents()

        MockCW.assert_called_once_with(service, "hello", parent=win)
        mock_worker.start.assert_called_once()

    win.close()
