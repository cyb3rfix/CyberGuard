"""Tests for Feature 3 — file attachment & document ingest pipeline."""

from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from core.rag.vector_store import VectorStore

_app = None


@pytest.fixture(scope="session", autouse=True)
def qt_app():
    global _app
    from PySide6.QtWidgets import QApplication
    _app = QApplication.instance() or QApplication([])
    yield _app


# ──────────────────────────────────────────────────────────────────────────────
# VectorStore factory methods
# ──────────────────────────────────────────────────────────────────────────────

def test_for_conversation_returns_vector_store():
    vs = VectorStore.for_conversation(42)
    assert isinstance(vs, VectorStore)
    assert vs._collection_name == "conv_42"


def test_for_conversation_different_ids_different_names():
    vs1 = VectorStore.for_conversation(1)
    vs2 = VectorStore.for_conversation(2)
    assert vs1._collection_name != vs2._collection_name


def test_vector_store_default_collection_name():
    from core.rag.vector_store import COLLECTION_NAME
    vs = VectorStore()
    assert vs._collection_name == COLLECTION_NAME


def test_delete_conversation_collection_handles_missing(tmp_path):
    """delete_conversation_collection must not raise if collection doesn't exist."""
    with patch("core.rag.vector_store.settings.VECTOR_DB_PATH", tmp_path):
        # No collection created — should silently succeed (logged warning only)
        VectorStore.delete_conversation_collection(9999)


# ──────────────────────────────────────────────────────────────────────────────
# RAGRetriever.embedding_service property
# ──────────────────────────────────────────────────────────────────────────────

def test_retriever_embedding_service_property():
    from core.rag.embeddings import EmbeddingService
    from core.rag.retriever import RAGRetriever

    svc = EmbeddingService()
    retriever = RAGRetriever(embedding_service=svc)
    assert retriever.embedding_service is svc


# ──────────────────────────────────────────────────────────────────────────────
# FileAttachmentChip widget
# ──────────────────────────────────────────────────────────────────────────────

def test_file_attachment_chip_shows_filename():
    from ui.widgets.file_attachment_chip import FileAttachmentChip

    path = Path("/tmp/report.pdf")
    chip = FileAttachmentChip(path)
    assert chip.file_path == path


def test_file_attachment_chip_remove_signal():
    from ui.widgets.file_attachment_chip import FileAttachmentChip

    path = Path("/tmp/notes.txt")
    chip = FileAttachmentChip(path)

    received: list[str] = []
    chip.remove_requested.connect(received.append)

    # find and click the remove button
    from PySide6.QtWidgets import QPushButton
    btn = chip.findChild(QPushButton, "btnChipRemove")
    assert btn is not None
    btn.click()

    assert received == [str(path)]


# ──────────────────────────────────────────────────────────────────────────────
# ChatScreen attachment API
# ──────────────────────────────────────────────────────────────────────────────

def test_chat_screen_attach_bar_hidden_initially():
    from ui.screens.chat_screen import ChatScreen

    screen = ChatScreen()
    assert not screen._attach_bar.isVisible()


def test_chat_screen_add_chip_shows_bar():
    from ui.screens.chat_screen import ChatScreen

    screen = ChatScreen()
    path = Path("/tmp/test.txt")
    screen._add_chip(path)
    assert not screen._attach_bar.isHidden()
    assert str(path) in screen._attached_files


def test_chat_screen_remove_chip_hides_bar_when_empty():
    from ui.screens.chat_screen import ChatScreen

    screen = ChatScreen()
    path = Path("/tmp/test.txt")
    screen._add_chip(path)
    screen._remove_chip(str(path))
    assert not screen._attach_bar.isVisible()
    assert not screen._attached_files


def test_chat_screen_duplicate_chip_ignored():
    from ui.screens.chat_screen import ChatScreen

    screen = ChatScreen()
    path = Path("/tmp/dup.txt")
    screen._add_chip(path)
    screen._add_chip(path)
    assert screen._chips_layout.count() == 1


def test_chat_screen_analyze_emits_signal():
    from ui.screens.chat_screen import ChatScreen

    screen = ChatScreen()
    path = Path("/tmp/doc.txt")
    screen._add_chip(path)

    received: list = []
    screen.analyze_files_requested.connect(received.append)
    screen._on_analyze()

    assert len(received) == 1
    assert path in received[0]


def test_chat_screen_set_ingest_progress():
    from ui.screens.chat_screen import ChatScreen

    screen = ChatScreen()
    screen.set_ingest_progress(1, 3)
    assert not screen._ingest_progress.isHidden()
    assert screen._ingest_progress.value() == 1
    assert screen._ingest_progress.maximum() == 3


def test_chat_screen_finish_ingest_clears_chips():
    from ui.screens.chat_screen import ChatScreen

    screen = ChatScreen()
    screen._add_chip(Path("/tmp/a.txt"))
    screen._add_chip(Path("/tmp/b.txt"))
    screen.set_ingest_progress(2, 2)
    screen.finish_ingest(10)

    assert not screen._attach_bar.isVisible()
    assert not screen._attached_files
    assert not screen._ingest_progress.isVisible()


# ──────────────────────────────────────────────────────────────────────────────
# DocumentIngestWorker
# ──────────────────────────────────────────────────────────────────────────────

def test_document_ingest_worker_done_signal(tmp_path):
    from PySide6.QtCore import QCoreApplication
    from ui.workers.document_ingest_worker import DocumentIngestWorker

    txt = tmp_path / "note.txt"
    txt.write_text("CyberGuard is an AI assistant for cybersecurity.\n" * 10)

    mock_emb_svc = MagicMock()
    mock_emb_svc.encode.return_value = np.zeros((1, 384), dtype=np.float32)

    chunks_done: list[int] = []
    errors: list[str] = []

    mock_store = MagicMock()
    mock_store.count = 0

    with patch("core.rag.vector_store.VectorStore.for_conversation") as mock_fc, \
         patch("core.rag.document_loader.DocumentLoader") as MockDL:

        mock_vs_instance = MagicMock()
        mock_fc.return_value = mock_vs_instance

        from core.rag.document_loader import Chunk
        mock_chunk = Chunk(
            text="CyberGuard is an AI assistant.",
            source="note.txt",
            chunk_index=0,
            language="en",
            char_start=0,
            char_end=30,
        )
        MockDL.return_value.load_file.return_value = [mock_chunk]

        worker = DocumentIngestWorker(
            paths=[txt],
            conversation_id=1,
            embedding_service=mock_emb_svc,
        )
        worker.done.connect(chunks_done.append)
        worker.error.connect(errors.append)
        worker.start()
        worker.wait(5000)
        QCoreApplication.processEvents()

    assert not errors, f"Unexpected errors: {errors}"
    assert chunks_done == [1]


def test_document_ingest_worker_error_signal(tmp_path):
    from PySide6.QtCore import QCoreApplication
    from ui.workers.document_ingest_worker import DocumentIngestWorker

    txt = tmp_path / "bad.txt"
    txt.write_text("hello")

    mock_emb_svc = MagicMock()
    errors: list[str] = []

    with patch("core.rag.vector_store.VectorStore.for_conversation",
               side_effect=RuntimeError("chroma unavailable")):

        worker = DocumentIngestWorker(
            paths=[txt],
            conversation_id=99,
            embedding_service=mock_emb_svc,
        )
        worker.error.connect(errors.append)
        worker.start()
        worker.wait(5000)
        QCoreApplication.processEvents()

    assert errors
    assert "chroma unavailable" in errors[0]
