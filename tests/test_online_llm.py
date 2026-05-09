"""Tests for OnlineLLM — mocked Groq client, tests full fallback chain."""

from __future__ import annotations

import pytest
from unittest.mock import MagicMock, patch, PropertyMock


MESSAGES = [{"role": "user", "content": "Hello"}]


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def _make_stream_chunks(*tokens: str):
    """Build a list of mock Groq streaming chunks."""
    chunks = []
    for tok in tokens:
        chunk = MagicMock()
        chunk.choices[0].delta.content = tok
        chunks.append(chunk)
    # Final chunk has None content
    end = MagicMock()
    end.choices[0].delta.content = None
    chunks.append(end)
    return chunks


def _make_non_stream_response(text: str):
    resp = MagicMock()
    resp.choices[0].message.content = text
    return resp


def _online_llm_with_client():
    from core.llm.online_llm import OnlineLLM
    llm = OnlineLLM(api_key="gsk_test")
    mock_client = MagicMock()
    with patch("groq.Groq", return_value=mock_client):
        llm.prepare()
    return llm, mock_client


# ------------------------------------------------------------------ #
# Import / basic state
# ------------------------------------------------------------------ #

def test_online_llm_import():
    from core.llm.online_llm import OnlineLLM
    assert OnlineLLM is not None


def test_online_llm_not_ready_without_key():
    from core.llm.online_llm import OnlineLLM
    llm = OnlineLLM(api_key="")
    llm.prepare()
    assert not llm.is_ready


def test_online_llm_ready_with_key():
    from core.llm.online_llm import OnlineLLM
    mock_client = MagicMock()
    with patch("groq.Groq", return_value=mock_client):
        llm = OnlineLLM(api_key="gsk_test")
        llm.prepare()
    assert llm.is_ready


def test_online_llm_generate_raises_if_not_ready():
    from core.llm.online_llm import OnlineLLM
    llm = OnlineLLM(api_key="")
    llm.prepare()
    with pytest.raises(RuntimeError):
        list(llm.generate(MESSAGES))


# ------------------------------------------------------------------ #
# Normal generation
# ------------------------------------------------------------------ #

def test_online_llm_stream_tokens():
    llm, client = _online_llm_with_client()
    client.chat.completions.create.return_value = _make_stream_chunks("Hello", " World")

    tokens = list(llm.generate(MESSAGES, stream=True))
    assert "Hello" in tokens
    assert " World" in tokens


def test_online_llm_no_stream():
    llm, client = _online_llm_with_client()
    client.chat.completions.create.return_value = _make_non_stream_response("Full text")

    result = list(llm.generate(MESSAGES, stream=False))
    assert result == ["Full text"]


# ------------------------------------------------------------------ #
# Three-tier fallback chain
# ------------------------------------------------------------------ #

def test_rate_limit_falls_to_tier2():
    """RateLimitError on primary → should call fallback model."""
    import groq as groq_module
    llm, client = _online_llm_with_client()

    call_count = 0
    def side_effect(**kwargs):
        nonlocal call_count
        call_count += 1
        if kwargs["model"] == llm._primary_model:
            raise groq_module.RateLimitError("rate limit", response=MagicMock(), body={})
        return _make_stream_chunks("Tier2 response")

    client.chat.completions.create.side_effect = side_effect
    tokens = list(llm.generate(MESSAGES, stream=True))
    assert call_count == 2
    assert "Tier2 response" in tokens


def test_connection_error_falls_to_tier3():
    """APIConnectionError → should delegate to offline LLM (Tier 3)."""
    import groq as groq_module
    llm, client = _online_llm_with_client()

    mock_offline = MagicMock()
    mock_offline.is_ready = True
    mock_offline.generate.return_value = iter(["offline answer"])
    llm._offline_llm = mock_offline

    client.chat.completions.create.side_effect = groq_module.APIConnectionError.__new__(
        groq_module.APIConnectionError
    )

    tokens = list(llm.generate(MESSAGES, stream=True))
    assert tokens == ["offline answer"]
    mock_offline.generate.assert_called_once()


def test_timeout_retries_then_tier3():
    """APITimeoutError → retry once → still fails → Tier 3."""
    import groq as groq_module
    llm, client = _online_llm_with_client()

    mock_offline = MagicMock()
    mock_offline.is_ready = True
    mock_offline.generate.return_value = iter(["offline fallback"])
    llm._offline_llm = mock_offline

    client.chat.completions.create.side_effect = groq_module.APITimeoutError.__new__(
        groq_module.APITimeoutError
    )

    with patch("time.sleep"):  # skip actual sleep
        tokens = list(llm.generate(MESSAGES, stream=True))

    assert tokens == ["offline fallback"]
    assert client.chat.completions.create.call_count == 2  # primary + retry


def test_authentication_error_raises():
    """AuthenticationError must propagate — no fallback."""
    import groq as groq_module
    llm, client = _online_llm_with_client()

    client.chat.completions.create.side_effect = groq_module.AuthenticationError(
        "invalid key", response=MagicMock(), body={}
    )

    with pytest.raises(groq_module.AuthenticationError):
        list(llm.generate(MESSAGES))


def test_tier3_returns_error_message_when_offline_unavailable():
    """If Tier 3 offline LLM is also not ready, yield Arabic error message."""
    import groq as groq_module
    llm, client = _online_llm_with_client()

    llm._offline_llm = None  # no offline fallback

    client.chat.completions.create.side_effect = groq_module.APIConnectionError.__new__(
        groq_module.APIConnectionError
    )

    tokens = list(llm.generate(MESSAGES, stream=True))
    combined = "".join(tokens)
    assert len(combined) > 0  # some error message returned


# ------------------------------------------------------------------ #
# LLMManager
# ------------------------------------------------------------------ #

def test_llm_manager_import():
    from core.llm.llm_manager import LLMManager
    assert LLMManager is not None


def test_llm_manager_invalid_mode():
    from core.llm.llm_manager import LLMManager
    mgr = LLMManager(mode="offline")
    with pytest.raises(ValueError):
        mgr.set_mode("invalid")


def test_llm_manager_generate_offline(tmp_path):
    from core.llm.llm_manager import LLMManager

    fake_model = tmp_path / "model.gguf"
    fake_model.touch()

    mock_llama = MagicMock()
    mock_llama.create_chat_completion.return_value = {
        "choices": [{"message": {"content": "offline answer"}}]
    }

    with patch("llama_cpp.Llama", return_value=mock_llama), \
         patch("config.settings.OFFLINE_LLM_PATH", fake_model):
        mgr = LLMManager(mode="offline")
        # Inject the fake path so OfflineLLM finds the file
        mgr._offline._model_path = fake_model
        mgr.prepare()

    result = mgr.generate_text(MESSAGES)
    assert result == "offline answer"


def test_llm_manager_mode_switch_persists(tmp_path):
    from core.llm.llm_manager import LLMManager, _SETTINGS_FILE

    with patch("core.llm.llm_manager._SETTINGS_FILE", tmp_path / "settings.json"), \
         patch("config.settings.OFFLINE_LLM_PATH", tmp_path / "nomodel.gguf"):
        mgr = LLMManager(mode="offline")
        mgr.set_mode("online", persist=True)
        assert mgr.mode == "online"
        assert (tmp_path / "settings.json").exists()


def test_llm_manager_generate_returns_error_when_no_backend():
    from core.llm.llm_manager import LLMManager

    with patch("config.settings.OFFLINE_LLM_PATH", __import__("pathlib").Path("/nonexistent/model.gguf")):
        mgr = LLMManager(mode="offline")
        # Don't call prepare() — no backend ready

    tokens = list(mgr.generate(MESSAGES))
    assert len("".join(tokens)) > 0
