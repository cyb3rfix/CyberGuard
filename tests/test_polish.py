"""Tests for Phase 11 polish: TTSWorker, show_error, TTS wiring, and bootstrap."""

from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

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
# TTSWorker
# ===================================================================

def test_tts_worker_imports():
    from ui.workers.tts_worker import TTSWorker
    assert TTSWorker is not None


def test_tts_worker_speak_queues_text():
    from ui.workers.tts_worker import TTSWorker

    worker = TTSWorker(MagicMock(), MagicMock())
    worker.speak("مرحباً")
    worker.stop()

    assert not worker._queue.empty()


def test_tts_worker_speak_ignores_whitespace():
    from ui.workers.tts_worker import TTSWorker

    worker = TTSWorker(MagicMock(), MagicMock())
    worker.speak("   ")  # whitespace only — should NOT be queued
    worker.stop()

    # Only the sentinel is in the queue (put by stop())
    item = worker._queue.get_nowait()
    assert item is None  # the sentinel
    assert worker._queue.empty()


def test_tts_worker_synthesizes_and_plays(qt_app):
    from ui.workers.tts_worker import TTSWorker

    tts = MagicMock()
    tts.synthesize.return_value = np.ones(100, dtype=np.float32)  # non-silent audio
    tts._sample_rate = 22050
    audio = MagicMock()

    started = []
    finished = []
    worker = TTSWorker(tts, audio)
    worker.speech_started.connect(lambda: started.append(True))
    worker.speech_finished.connect(lambda: finished.append(True))
    worker.start()

    worker.speak("hello")
    worker.stop()
    worker.wait(3000)
    qt_app.processEvents()

    tts.synthesize.assert_called_once_with("hello")
    audio.play.assert_called_once()
    assert len(started) == 1
    assert len(finished) == 1


def test_tts_worker_stop_exits_loop(qt_app):
    from ui.workers.tts_worker import TTSWorker

    worker = TTSWorker(MagicMock(), MagicMock())
    worker.start()
    QThread.msleep(50)
    worker.stop()
    stopped = worker.wait(3000)
    assert stopped
    assert not worker.isRunning()


def test_tts_worker_error_emits_signal(qt_app):
    from ui.workers.tts_worker import TTSWorker

    tts = MagicMock()
    tts.synthesize.side_effect = RuntimeError("TTS crash")
    tts._sample_rate = 22050

    errors = []
    worker = TTSWorker(tts, MagicMock())
    worker.error.connect(lambda msg: errors.append(msg))
    worker.start()

    worker.speak("boom")
    worker.stop()
    worker.wait(3000)
    qt_app.processEvents()

    assert len(errors) == 1
    assert "TTS crash" in errors[0]


# ===================================================================
# ChatScreen.show_error
# ===================================================================

def test_chat_screen_show_error_adds_widget(qt_app):
    from ui.screens.chat_screen import ChatScreen

    screen = ChatScreen()
    before = screen._chat_layout.count()
    screen.show_error("اتصال مفقود")
    assert screen._chat_layout.count() == before + 1


def test_chat_screen_show_error_text_visible(qt_app):
    from ui.screens.chat_screen import ChatScreen
    from PySide6.QtWidgets import QLabel

    screen = ChatScreen()
    screen.show_error("خطأ فادح")
    item = screen._chat_layout.itemAt(screen._chat_layout.count() - 1)
    label = item.widget()
    assert isinstance(label, QLabel)
    assert "خطأ فادح" in label.text()


# ===================================================================
# MainWindow TTS wiring
# ===================================================================

def test_main_window_set_tts_worker_stores_reference(qt_app):
    from ui.main_window import MainWindow
    from ui.workers.tts_worker import TTSWorker

    win = MainWindow()
    worker = TTSWorker(MagicMock(), MagicMock())
    win.set_tts_worker(worker)

    assert win._tts_worker is worker
    worker.stop()
    win.close()


def test_main_window_chat_error_calls_show_error(qt_app):
    """Worker error signal routes to ChatScreen.show_error() via MainWindow."""
    from ui.main_window import MainWindow

    win = MainWindow()
    service = MagicMock()
    service.chat.side_effect = RuntimeError("backend down")
    win.set_conversation_service(service)
    win._login.login_success.emit("Bob")

    before = win._chat._chat_layout.count()

    with patch("ui.workers.chat_worker.ChatWorker") as MockCW:
        mock_worker = MagicMock()
        mock_worker.token_ready = MagicMock()
        mock_worker.done = MagicMock()
        mock_worker.error = MagicMock()
        MockCW.return_value = mock_worker

        win._chat._text_input.setText("hello")
        win._chat._send_btn.click()
        qt_app.processEvents()

        # Simulate worker emitting an error
        error_slot = mock_worker.error.connect.call_args[0][0]
        error_slot("backend down")
        qt_app.processEvents()

    assert win._chat._chat_layout.count() > before
    win.close()
