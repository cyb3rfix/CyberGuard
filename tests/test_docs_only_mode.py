"""Tests for Feature 4 — Docs-only answer mode."""

from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from unittest.mock import MagicMock, patch

import numpy as np
import pytest

_app = None


@pytest.fixture(scope="session", autouse=True)
def qt_app():
    global _app
    from PySide6.QtWidgets import QApplication
    _app = QApplication.instance() or QApplication([])
    yield _app


# ──────────────────────────────────────────────────────────────────────────────
# _is_greeting_or_identity helper
# ──────────────────────────────────────────────────────────────────────────────

def test_greeting_en_hello():
    from core.conversation.conversation_service import _is_greeting_or_identity
    assert _is_greeting_or_identity("Hello there!") is True


def test_greeting_en_who_are_you():
    from core.conversation.conversation_service import _is_greeting_or_identity
    assert _is_greeting_or_identity("Who are you?") is True


def test_greeting_ar_marhaba():
    from core.conversation.conversation_service import _is_greeting_or_identity
    assert _is_greeting_or_identity("مرحباً كيف حالك؟") is True


def test_greeting_ar_man_anta():
    from core.conversation.conversation_service import _is_greeting_or_identity
    assert _is_greeting_or_identity("من أنت؟") is True


def test_not_greeting_technical_question():
    from core.conversation.conversation_service import _is_greeting_or_identity
    assert _is_greeting_or_identity("ما هي عاصمة فرنسا؟") is False


def test_not_greeting_cybersecurity_question():
    from core.conversation.conversation_service import _is_greeting_or_identity
    assert _is_greeting_or_identity("What is SQL injection?") is False


# ──────────────────────────────────────────────────────────────────────────────
# ConversationService.set_docs_only / docs_only property
# ──────────────────────────────────────────────────────────────────────────────

def _make_ready_service():
    from core.conversation.conversation_service import ConversationService
    mock_llm = MagicMock()
    mock_llm.is_ready = True
    mock_rag = MagicMock()
    mock_rag.is_ready = True
    svc = ConversationService(llm_manager=mock_llm, rag_retriever=mock_rag)
    return svc


def test_docs_only_default_false():
    svc = _make_ready_service()
    assert svc.docs_only is False


def test_set_docs_only_true():
    svc = _make_ready_service()
    svc.set_docs_only(True)
    assert svc.docs_only is True


def test_set_docs_only_toggle():
    svc = _make_ready_service()
    svc.set_docs_only(True)
    svc.set_docs_only(False)
    assert svc.docs_only is False


# ──────────────────────────────────────────────────────────────────────────────
# chat() — docs_only mode behaviour
# ──────────────────────────────────────────────────────────────────────────────

def test_docs_only_greeting_returns_without_llm():
    svc = _make_ready_service()
    svc.set_docs_only(True)
    svc._conversation_id = 1

    tokens = list(svc.chat("مرحباً!"))
    assert tokens          # non-empty response
    # LLM should NOT have been called
    svc._llm.generate.assert_not_called()


def test_docs_only_no_docs_returns_refusal():
    svc = _make_ready_service()
    svc.set_docs_only(True)
    svc._conversation_id = 99   # no docs ingested for this conv

    mock_store = MagicMock()
    mock_store.count = 0

    with patch("core.rag.vector_store.VectorStore.for_conversation", return_value=mock_store):
        tokens = list(svc.chat("ما هي عاصمة فرنسا؟"))

    reply = "".join(tokens)
    assert "⚠" in reply or "لم أجد" in reply or "couldn't find" in reply
    svc._llm.generate.assert_not_called()


def test_docs_only_irrelevant_chunks_returns_refusal():
    svc = _make_ready_service()
    svc.set_docs_only(True)
    svc._conversation_id = 5

    far_chunk = {"id": "c1", "text": "...", "metadata": {"source": "doc.txt"}, "distance": 0.9}

    mock_store = MagicMock()
    mock_store.count = 1
    mock_store.query.return_value = [far_chunk]
    svc._rag.embedding_service.encode_query.return_value = np.zeros(384)

    with patch("core.rag.vector_store.VectorStore.for_conversation", return_value=mock_store):
        tokens = list(svc.chat("ما هي عاصمة فرنسا؟"))

    reply = "".join(tokens)
    assert "⚠" in reply or "لم أجد" in reply or "couldn't find" in reply


def test_docs_only_relevant_chunks_calls_llm():
    svc = _make_ready_service()
    svc.set_docs_only(True)
    svc._conversation_id = 7
    svc._llm.generate.return_value = iter(["The", " answer", " is", " X."])

    close_chunk = {
        "id": "c1",
        "text": "SQL injection is an attack that...",
        "metadata": {"source": "guide.pdf"},
        "distance": 0.2,   # relevant
    }

    mock_store = MagicMock()
    mock_store.count = 1
    mock_store.query.return_value = [close_chunk]
    svc._rag.embedding_service.encode_query.return_value = np.zeros(384)

    with patch("core.rag.vector_store.VectorStore.for_conversation", return_value=mock_store):
        tokens = list(svc.chat("What is SQL injection?"))

    assert tokens
    svc._llm.generate.assert_called_once()


def test_normal_mode_unchanged_after_toggle():
    svc = _make_ready_service()
    svc._llm.generate.return_value = iter(["Normal", " reply."])
    svc._rag.build_rag_prompt.return_value = [
        {"role": "system", "content": "You are CyberGuard."},
        {"role": "user", "content": "Tell me about firewalls"},
    ]
    svc.set_docs_only(False)
    tokens = list(svc.chat("Tell me about firewalls"))
    assert tokens
    svc._llm.generate.assert_called_once()


# ──────────────────────────────────────────────────────────────────────────────
# ChatScreen — toggle button
# ──────────────────────────────────────────────────────────────────────────────

def test_chat_screen_has_docs_only_button():
    from ui.screens.chat_screen import ChatScreen
    screen = ChatScreen()
    assert hasattr(screen, "_btn_docs_only")


def test_chat_screen_toggle_emits_signal():
    from ui.screens.chat_screen import ChatScreen
    screen = ChatScreen()
    received: list[bool] = []
    screen.docs_only_toggled.connect(received.append)
    screen._btn_docs_only.click()
    assert received == [True]
    screen._btn_docs_only.click()
    assert received == [True, False]


def test_chat_screen_clear_chat_resets_toggle():
    from ui.screens.chat_screen import ChatScreen
    screen = ChatScreen()
    screen._btn_docs_only.click()   # enable
    assert screen.docs_only_active is True
    screen.clear_chat()
    assert screen.docs_only_active is False


def test_chat_screen_toggle_changes_object_name():
    from ui.screens.chat_screen import ChatScreen
    screen = ChatScreen()
    assert screen._btn_docs_only.objectName() == "btnDocsOnlyOff"
    screen._btn_docs_only.click()
    assert screen._btn_docs_only.objectName() == "btnDocsOnlyOn"
