"""Online LLM using Groq API with three-tier fallback."""

from __future__ import annotations

import time
from typing import Generator

from config import settings
from core.llm.base_llm import BaseLLM
from utils.logger import logger


class OnlineLLM(BaseLLM):
    """Groq-backed LLM with three-tier fallback:

    Tier 1 (PRIMARY)  — llama-3.3-70b-versatile  (best Arabic + RAG quality)
    Tier 2 (FALLBACK) — llama-3.1-8b-instant     (on RateLimitError)
    Tier 3 (OFFLINE)  — delegates to OfflineLLM  (on connection/timeout errors)

    Error-handling table (from Prompt.md):
      RateLimitError       → Tier 2 immediately
      APIConnectionError   → Tier 3 + toast
      APITimeoutError      → retry once after 2 s → Tier 3
      AuthenticationError  → raise (no fallback)
      BadRequestError      → log + raise
      anything else        → log + Tier 3
    """

    def __init__(
        self,
        api_key: str = settings.GROQ_API_KEY,
        primary_model: str = settings.GROQ_PRIMARY_MODEL,
        fallback_model: str = settings.GROQ_FALLBACK_MODEL,
        timeout: int = settings.GROQ_TIMEOUT,
        max_tokens: int = settings.GROQ_MAX_TOKENS,
        temperature: float = settings.LLM_TEMPERATURE,
        offline_llm: "BaseLLM | None" = None,
    ) -> None:
        self._api_key = api_key
        self._primary_model = primary_model
        self._fallback_model = fallback_model
        self._timeout = timeout
        self._max_tokens = max_tokens
        self._temperature = temperature
        self._offline_llm = offline_llm
        self._client = None
        self._current_model = primary_model

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def prepare(self) -> None:
        """Instantiate Groq client. No network call yet."""
        if not self._api_key:
            logger.warning("OnlineLLM: no GROQ_API_KEY — online LLM unavailable")
            return

        from groq import Groq
        self._client = Groq(api_key=self._api_key)
        logger.info(f"OnlineLLM ready — primary={self._primary_model}")

    @property
    def is_ready(self) -> bool:
        return self._client is not None

    @property
    def current_model(self) -> str:
        return self._current_model

    @current_model.setter
    def current_model(self, model: str) -> None:
        self._current_model = model
        logger.info(f"OnlineLLM model → {model}")

    # ------------------------------------------------------------------ #
    # Inference
    # ------------------------------------------------------------------ #

    def generate(
        self,
        messages: list[dict],
        stream: bool = True,
    ) -> Generator[str, None, None]:
        """Generate a response via Groq, with automatic tier fallback.

        Args:
            messages: OpenAI-format message list.
            stream: Yield tokens if True, else yield one complete string.

        Yields:
            Token strings.
        """
        if self._client is None:
            raise RuntimeError("OnlineLLM: not ready — missing API key or prepare() not called")

        yield from self._call_with_fallback(messages, stream=stream)

    def _call_with_fallback(
        self,
        messages: list[dict],
        stream: bool,
    ) -> Generator[str, None, None]:
        import groq as groq_module

        # --- Tier 1: primary model ---
        try:
            yield from self._call_groq(self._primary_model, messages, stream)
            return
        except groq_module.RateLimitError:
            logger.warning(f"RateLimitError on {self._primary_model} — trying Tier 2")
        except groq_module.AuthenticationError as exc:
            logger.error(f"AuthenticationError: {exc}")
            raise
        except groq_module.BadRequestError as exc:
            logger.error(f"BadRequestError: {exc}")
            raise
        except groq_module.APITimeoutError:
            logger.warning(f"Timeout on {self._primary_model} — retrying once")
            time.sleep(2)
            try:
                yield from self._call_groq(self._primary_model, messages, stream)
                return
            except Exception as exc:
                logger.warning(f"Retry failed ({exc}) — falling to Tier 3")
                yield from self._tier3(messages, stream)
                return
        except groq_module.APIConnectionError as exc:
            logger.warning(f"APIConnectionError: {exc} — falling to Tier 3")
            yield from self._tier3(messages, stream)
            return
        except Exception as exc:
            logger.warning(f"Unexpected error on Tier 1 ({exc}) — falling to Tier 3")
            yield from self._tier3(messages, stream)
            return

        # --- Tier 2: fallback model ---
        try:
            yield from self._call_groq(self._fallback_model, messages, stream)
            return
        except groq_module.AuthenticationError as exc:
            logger.error(f"AuthenticationError on Tier 2: {exc}")
            raise
        except Exception as exc:
            logger.warning(f"Tier 2 failed ({exc}) — falling to Tier 3")
            yield from self._tier3(messages, stream)

    def _call_groq(
        self,
        model: str,
        messages: list[dict],
        stream: bool,
    ) -> Generator[str, None, None]:
        """Make the actual Groq API call."""
        self._current_model = model
        response = self._client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=self._temperature,
            max_tokens=self._max_tokens,
            stream=stream,
            timeout=self._timeout,
        )

        if stream:
            for chunk in response:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta
        else:
            yield response.choices[0].message.content

    def _tier3(
        self,
        messages: list[dict],
        stream: bool,
    ) -> Generator[str, None, None]:
        """Delegate to offline LLM (Tier 3)."""
        if self._offline_llm is not None and self._offline_llm.is_ready:
            logger.info("Switched to offline LLM (Tier 3)")
            yield from self._offline_llm.generate(messages, stream=stream)
        else:
            logger.error("Tier 3 unavailable — no offline LLM ready")
            yield (
                "⚠️ لا يوجد اتصال بالإنترنت ولا يتوفر نموذج محلي.\n\n"
                "لتفعيل الوضع المحلي: حمّل ملف GGUF إلى data/models/llm/ "
                "ثم أعد تشغيل التطبيق."
            )
