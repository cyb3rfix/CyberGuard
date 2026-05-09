"""Tests for OfflineLLM — mocked llama_cpp, no model file required."""

from __future__ import annotations

import pytest
from unittest.mock import MagicMock, patch


MESSAGES = [{"role": "user", "content": "Hello"}]


def test_offline_llm_import():
    from core.llm.offline_llm import OfflineLLM
    assert OfflineLLM is not None


def test_offline_llm_not_ready_before_prepare():
    from core.llm.offline_llm import OfflineLLM
    llm = OfflineLLM()
    assert not llm.is_ready


def test_offline_llm_generate_raises_if_not_prepared():
    from core.llm.offline_llm import OfflineLLM
    llm = OfflineLLM()
    with pytest.raises(RuntimeError, match="prepare"):
        list(llm.generate(MESSAGES))


def test_offline_llm_prepare_raises_if_model_missing(tmp_path):
    from core.llm.offline_llm import OfflineLLM
    llm = OfflineLLM(model_path=tmp_path / "nonexistent.gguf")
    with pytest.raises(FileNotFoundError):
        llm.prepare()


def test_offline_llm_prepare_loads_model(tmp_path):
    from core.llm.offline_llm import OfflineLLM

    fake_model = tmp_path / "model.gguf"
    fake_model.touch()

    mock_llama = MagicMock()
    with patch("llama_cpp.Llama", return_value=mock_llama):
        llm = OfflineLLM(model_path=fake_model)
        llm.prepare()

    assert llm.is_ready


def test_offline_llm_generate_stream(tmp_path):
    from core.llm.offline_llm import OfflineLLM

    fake_model = tmp_path / "model.gguf"
    fake_model.touch()

    def fake_chunks():
        for tok in ["Hello", " ", "World"]:
            yield {"choices": [{"delta": {"content": tok}}]}

    mock_llama = MagicMock()
    mock_llama.create_chat_completion.return_value = fake_chunks()

    with patch("llama_cpp.Llama", return_value=mock_llama):
        llm = OfflineLLM(model_path=fake_model)
        llm.prepare()

    tokens = list(llm.generate(MESSAGES, stream=True))
    assert tokens == ["Hello", " ", "World"]


def test_offline_llm_generate_no_stream(tmp_path):
    from core.llm.offline_llm import OfflineLLM

    fake_model = tmp_path / "model.gguf"
    fake_model.touch()

    mock_llama = MagicMock()
    mock_llama.create_chat_completion.return_value = {
        "choices": [{"message": {"content": "Full response"}}]
    }

    with patch("llama_cpp.Llama", return_value=mock_llama):
        llm = OfflineLLM(model_path=fake_model)
        llm.prepare()

    result = list(llm.generate(MESSAGES, stream=False))
    assert result == ["Full response"]


def test_offline_llm_skips_none_tokens(tmp_path):
    from core.llm.offline_llm import OfflineLLM

    fake_model = tmp_path / "model.gguf"
    fake_model.touch()

    def fake_chunks():
        yield {"choices": [{"delta": {"content": "Hi"}}]}
        yield {"choices": [{"delta": {}}]}          # no content key
        yield {"choices": [{"delta": {"content": None}}]}  # None content
        yield {"choices": [{"delta": {"content": "!"}}]}

    mock_llama = MagicMock()
    mock_llama.create_chat_completion.return_value = fake_chunks()

    with patch("llama_cpp.Llama", return_value=mock_llama):
        llm = OfflineLLM(model_path=fake_model)
        llm.prepare()

    tokens = list(llm.generate(MESSAGES, stream=True))
    assert tokens == ["Hi", "!"]
