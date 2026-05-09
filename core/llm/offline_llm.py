"""Offline LLM using llama-cpp-python (GGUF model, CPU)."""

from __future__ import annotations

from pathlib import Path
from typing import Generator

from config import settings
from core.llm.base_llm import BaseLLM
from utils.logger import logger


class OfflineLLM(BaseLLM):
    """Wraps llama-cpp-python Llama for local CPU inference.

    The model is loaded once via prepare() and reused for all requests.
    Streaming yields tokens as they arrive; non-streaming collects them.
    """

    def __init__(
        self,
        model_path: Path = settings.OFFLINE_LLM_PATH,
        n_ctx: int = settings.LLM_N_CTX,
        n_threads: int = settings.LLM_N_THREADS,
        n_batch: int = settings.LLM_N_BATCH,
        temperature: float = settings.LLM_TEMPERATURE,
        n_gpu_layers: int = 0,
    ) -> None:
        self._model_path = model_path
        self._n_ctx = n_ctx
        self._n_threads = n_threads
        self._n_batch = n_batch
        self._temperature = temperature
        self._n_gpu_layers = n_gpu_layers
        self._llm = None

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def prepare(self) -> None:
        """Load the GGUF model into memory. Must be called before generate()."""
        from llama_cpp import Llama

        if not self._model_path.exists():
            raise FileNotFoundError(
                f"GGUF model not found: {self._model_path}\n"
                "Run scripts/download_models.sh to download it."
            )

        logger.info(f"Loading GGUF model from {self._model_path} "
                    f"(ctx={self._n_ctx}, threads={self._n_threads})")
        self._llm = Llama(
            model_path=str(self._model_path),
            n_ctx=self._n_ctx,
            n_threads=self._n_threads,
            n_batch=self._n_batch,
            n_gpu_layers=self._n_gpu_layers,
            verbose=False,
        )
        logger.info("Offline LLM ready")

    @property
    def is_ready(self) -> bool:
        return self._llm is not None

    # ------------------------------------------------------------------ #
    # Inference
    # ------------------------------------------------------------------ #

    def generate(
        self,
        messages: list[dict],
        stream: bool = True,
    ) -> Generator[str, None, None]:
        """Generate a response using the local GGUF model.

        Args:
            messages: OpenAI-format message list.
            stream: Yield tokens one-by-one if True, else one full string.

        Yields:
            Token strings.

        Raises:
            RuntimeError: If prepare() has not been called.
        """
        if self._llm is None:
            raise RuntimeError("OfflineLLM: call prepare() before generate()")

        response = self._llm.create_chat_completion(
            messages=messages,
            temperature=self._temperature,
            max_tokens=settings.GROQ_MAX_TOKENS,
            stream=stream,
        )

        if stream:
            for chunk in response:
                delta = chunk["choices"][0].get("delta", {})
                token = delta.get("content")
                if token:
                    yield token
        else:
            text = response["choices"][0]["message"]["content"]
            yield text
