"""Tests for ConversationService — all unit tests (mocked LLM + RAG)."""

from __future__ import annotations

import pytest
from unittest.mock import MagicMock, patch


# ===================================================================
# Helpers
# ===================================================================

def _make_mock_llm(tokens=("Hello", " world", "!")):
    llm = MagicMock()
    llm.is_ready = True
    llm.generate.return_value = iter(tokens)
    return llm


def _make_mock_rag(retrieved_text="CyberGuard is an AI assistant."):
    rag = MagicMock()
    rag.is_ready = True
    rag.build_rag_prompt.return_value = [
        {"role": "system", "content": f"Context: {retrieved_text}"},
        {"role": "user", "content": "What is CyberGuard?"},
    ]
    return rag


# ===================================================================
# Import + construction
# ===================================================================

def test_conversation_service_import():
    from core.conversation.conversation_service import ConversationService
    assert ConversationService is not None


def test_conversation_service_not_ready_before_prepare():
    from core.conversation.conversation_service import ConversationService
    svc = ConversationService()
    assert not svc.is_ready


def test_conversation_service_ready_with_injected_deps():
    from core.conversation.conversation_service import ConversationService
    svc = ConversationService(llm_manager=_make_mock_llm(), rag_retriever=_make_mock_rag())
    assert svc.is_ready


# ===================================================================
# prepare()
# ===================================================================

def test_conversation_service_prepare_calls_subsystems():
    from core.conversation.conversation_service import ConversationService

    mock_llm = MagicMock()
    mock_llm.is_ready = False
    mock_rag = MagicMock()
    mock_rag.is_ready = False

    svc = ConversationService(llm_manager=mock_llm, rag_retriever=mock_rag)
    svc.prepare()

    mock_llm.prepare.assert_called_once()
    mock_rag.prepare.assert_called_once()


def test_conversation_service_prepare_skips_ready_subsystems():
    from core.conversation.conversation_service import ConversationService

    mock_llm = _make_mock_llm()   # is_ready = True
    mock_rag = _make_mock_rag()   # is_ready = True

    svc = ConversationService(llm_manager=mock_llm, rag_retriever=mock_rag)
    svc.prepare()

    mock_llm.prepare.assert_not_called()
    mock_rag.prepare.assert_not_called()


# ===================================================================
# chat()
# ===================================================================

def test_conversation_service_chat_yields_tokens():
    from core.conversation.conversation_service import ConversationService

    svc = ConversationService(llm_manager=_make_mock_llm(), rag_retriever=_make_mock_rag())
    tokens = list(svc.chat("What is CyberGuard?"))
    assert tokens == ["Hello", " world", "!"]


def test_conversation_service_chat_full_response():
    from core.conversation.conversation_service import ConversationService

    svc = ConversationService(
        llm_manager=_make_mock_llm(("CyberGuard", " is great")),
        rag_retriever=_make_mock_rag(),
    )
    response = "".join(svc.chat("Tell me about CyberGuard"))
    assert response == "CyberGuard is great"


def test_conversation_service_chat_raises_if_not_ready():
    from core.conversation.conversation_service import ConversationService

    svc = ConversationService()
    with pytest.raises(RuntimeError, match="prepare"):
        list(svc.chat("hello"))


def test_conversation_service_chat_passes_messages_to_llm():
    from core.conversation.conversation_service import ConversationService

    mock_llm = _make_mock_llm()
    mock_rag = _make_mock_rag()
    svc = ConversationService(llm_manager=mock_llm, rag_retriever=mock_rag)
    list(svc.chat("What is CyberGuard?"))

    mock_llm.generate.assert_called_once()
    messages_sent = mock_llm.generate.call_args[0][0]
    assert messages_sent[0]["role"] == "system"
    assert messages_sent[-1]["role"] == "user"


# ===================================================================
# History management
# ===================================================================

def test_conversation_service_history_updated_after_chat():
    from core.conversation.conversation_service import ConversationService

    svc = ConversationService(llm_manager=_make_mock_llm(), rag_retriever=_make_mock_rag())
    assert svc.history == []

    list(svc.chat("What is CyberGuard?"))

    assert len(svc.history) == 2
    assert svc.history[0]["role"] == "user"
    assert svc.history[1]["role"] == "assistant"
    assert svc.history[1]["content"] == "Hello world!"


def test_conversation_service_clear_history():
    from core.conversation.conversation_service import ConversationService

    svc = ConversationService(llm_manager=_make_mock_llm(), rag_retriever=_make_mock_rag())
    list(svc.chat("first question"))
    assert len(svc.history) == 2

    svc.clear_history()
    assert svc.history == []


def test_conversation_service_history_injected_on_second_turn():
    from core.conversation.conversation_service import ConversationService

    mock_rag = _make_mock_rag()

    def fresh_tokens(*args, **kwargs):
        return iter(["turn2_response"])

    mock_llm = MagicMock()
    mock_llm.is_ready = True
    mock_llm.generate.side_effect = [
        iter(["turn1_response"]),
        iter(["turn2_response"]),
    ]

    svc = ConversationService(llm_manager=mock_llm, rag_retriever=mock_rag)
    list(svc.chat("First question"))
    list(svc.chat("Second question"))

    # Second call should have history injected
    second_call_messages = mock_llm.generate.call_args_list[1][0][0]
    roles = [m["role"] for m in second_call_messages]
    # system + user (turn1) + assistant (turn1) + user (turn2)
    assert roles.count("user") == 2
    assert roles.count("assistant") == 1


def test_conversation_service_max_history_trimmed():
    from core.conversation.conversation_service import ConversationService

    mock_rag = _make_mock_rag()
    mock_llm = MagicMock()
    mock_llm.is_ready = True
    mock_llm.generate.side_effect = [iter([f"r{i}"]) for i in range(20)]

    svc = ConversationService(
        llm_manager=mock_llm,
        rag_retriever=mock_rag,
        max_history=3,
    )

    for i in range(10):
        list(svc.chat(f"question {i}"))

    # max_history=3 → at most 6 messages (3 pairs)
    assert len(svc.history) <= 6


def test_conversation_service_history_is_copy():
    from core.conversation.conversation_service import ConversationService

    svc = ConversationService(llm_manager=_make_mock_llm(), rag_retriever=_make_mock_rag())
    list(svc.chat("test"))

    hist = svc.history
    hist.clear()
    assert len(svc.history) == 2  # original unaffected
