"""Tests for Feature 5 — Knowledge Base management."""

from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

_app = None


@pytest.fixture(scope="session", autouse=True)
def qt_app():
    global _app
    from PySide6.QtWidgets import QApplication
    _app = QApplication.instance() or QApplication([])
    yield _app


# ──────────────────────────────────────────────────────────────────────────────
# KnowledgeBaseScreen
# ──────────────────────────────────────────────────────────────────────────────

def test_kb_screen_imports():
    from ui.screens.knowledge_base_screen import KnowledgeBaseScreen
    assert KnowledgeBaseScreen is not None


def test_kb_screen_instantiates():
    from ui.screens.knowledge_base_screen import KnowledgeBaseScreen
    screen = KnowledgeBaseScreen()
    assert screen is not None


def test_kb_screen_load_files_empty_dir(tmp_path):
    from ui.screens.knowledge_base_screen import KnowledgeBaseScreen
    screen = KnowledgeBaseScreen()
    screen.load_files(tmp_path)
    # Should show empty label, not crash
    assert screen._list_layout.count() == 1


def test_kb_screen_load_files_shows_txt(tmp_path):
    from ui.screens.knowledge_base_screen import KnowledgeBaseScreen
    (tmp_path / "guide.txt").write_text("security guide")
    (tmp_path / "readme.md").write_text("# readme")
    screen = KnowledgeBaseScreen()
    screen.load_files(tmp_path)
    assert screen._list_layout.count() == 2


def test_kb_screen_ignores_unsupported_extensions(tmp_path):
    from ui.screens.knowledge_base_screen import KnowledgeBaseScreen
    (tmp_path / "data.csv").write_text("a,b,c")
    (tmp_path / "image.png").write_bytes(b"\x89PNG")
    screen = KnowledgeBaseScreen()
    screen.load_files(tmp_path)
    assert screen._list_layout.count() == 1   # only empty label


def test_kb_screen_back_signal():
    from ui.screens.knowledge_base_screen import KnowledgeBaseScreen
    screen = KnowledgeBaseScreen()
    received = []
    screen.back_requested.connect(lambda: received.append(True))
    from PySide6.QtWidgets import QPushButton
    btn = screen.findChild(QPushButton, "btnIcon")
    assert btn is not None
    btn.click()
    assert received


def test_kb_screen_add_requested_signal(monkeypatch):
    from ui.screens.knowledge_base_screen import KnowledgeBaseScreen
    screen = KnowledgeBaseScreen()
    received = []
    screen.add_requested.connect(received.append)
    monkeypatch.setattr(
        "ui.screens.knowledge_base_screen.QFileDialog.getOpenFileName",
        lambda *a, **kw: ("/tmp/test.txt", ""),
    )
    screen._on_add()
    assert received == ["/tmp/test.txt"]


def test_kb_screen_add_no_file_selected(monkeypatch):
    from ui.screens.knowledge_base_screen import KnowledgeBaseScreen
    screen = KnowledgeBaseScreen()
    received = []
    screen.add_requested.connect(received.append)
    monkeypatch.setattr(
        "ui.screens.knowledge_base_screen.QFileDialog.getOpenFileName",
        lambda *a, **kw: ("", ""),
    )
    screen._on_add()
    assert not received


def test_kb_screen_set_busy_disables_button():
    from ui.screens.knowledge_base_screen import KnowledgeBaseScreen
    screen = KnowledgeBaseScreen()
    screen.set_busy(True)
    assert not screen._btn_add.isEnabled()
    screen.set_busy(False)
    assert screen._btn_add.isEnabled()


def test_kb_screen_show_status_ok():
    from ui.screens.knowledge_base_screen import KnowledgeBaseScreen
    screen = KnowledgeBaseScreen()
    screen.show_status("تم بنجاح", ok=True)
    assert screen._status_label.text() == "تم بنجاح"
    assert screen._status_label.objectName() == "lblStatusOk"


def test_kb_screen_show_status_error():
    from ui.screens.knowledge_base_screen import KnowledgeBaseScreen
    screen = KnowledgeBaseScreen()
    screen.show_status("خطأ ما", ok=False)
    assert screen._status_label.objectName() == "lblStatusErr"


# ──────────────────────────────────────────────────────────────────────────────
# KBIngestWorker
# ──────────────────────────────────────────────────────────────────────────────

def test_kb_ingest_worker_imports():
    from ui.workers.kb_ingest_worker import KBIngestWorker
    assert KBIngestWorker is not None


def test_kb_ingest_worker_done_signal(tmp_path):
    from PySide6.QtCore import QCoreApplication
    from ui.workers.kb_ingest_worker import KBIngestWorker

    src = tmp_path / "doc.txt"
    src.write_text("CyberGuard protects networks.")
    kb_dir = tmp_path / "kb"
    kb_dir.mkdir()

    mock_retriever = MagicMock()
    mock_retriever.ingest_file.return_value = 3

    done: list[int] = []
    errors: list[str] = []

    worker = KBIngestWorker(src, kb_dir, mock_retriever)
    worker.done.connect(done.append)
    worker.error.connect(errors.append)
    worker.start()
    worker.wait(5000)
    QCoreApplication.processEvents()

    assert not errors
    assert done == [3]
    assert (kb_dir / "doc.txt").exists()


def test_kb_ingest_worker_error_signal(tmp_path):
    from PySide6.QtCore import QCoreApplication
    from ui.workers.kb_ingest_worker import KBIngestWorker

    src = tmp_path / "fail.txt"
    src.write_text("hello")
    kb_dir = tmp_path / "kb"
    kb_dir.mkdir()

    mock_retriever = MagicMock()
    mock_retriever.ingest_file.side_effect = RuntimeError("embedding failed")

    errors: list[str] = []
    worker = KBIngestWorker(src, kb_dir, mock_retriever)
    worker.error.connect(errors.append)
    worker.start()
    worker.wait(5000)
    QCoreApplication.processEvents()

    assert errors
    assert "embedding failed" in errors[0]


# ──────────────────────────────────────────────────────────────────────────────
# SettingsScreen — show_kb signal
# ──────────────────────────────────────────────────────────────────────────────

def test_settings_screen_has_kb_button():
    from ui.screens.settings_screen import SettingsScreen
    screen = SettingsScreen()
    assert hasattr(screen, "_btn_kb")


def test_settings_screen_kb_button_emits_signal():
    from ui.screens.settings_screen import SettingsScreen
    screen = SettingsScreen()
    received = []
    screen.show_kb.connect(lambda: received.append(True))
    screen._btn_kb.click()
    assert received


# ──────────────────────────────────────────────────────────────────────────────
# MainWindow — SCREEN_KB navigation
# ──────────────────────────────────────────────────────────────────────────────

def test_main_window_has_kb_screen():
    from ui.main_window import MainWindow
    win = MainWindow()
    assert hasattr(win, "_kb")
    assert win.SCREEN_KB in win._screens


def test_main_window_show_kb_navigates(tmp_path):
    from ui.main_window import MainWindow
    win = MainWindow()
    with patch("ui.main_window.settings") as mock_cfg:
        mock_cfg.DATA_DIR = tmp_path
        mock_cfg.WINDOW_SIZE = (800, 600)
        (tmp_path / "knowledge_base").mkdir(exist_ok=True)
        win._on_show_kb()
    assert win._stack.currentWidget() is win._kb
