"""Abstract base for LLM backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generator


class BaseLLM(ABC):
    """Common interface for all LLM backends."""

    @abstractmethod
    def generate(
        self,
        messages: list[dict],
        stream: bool = True,
    ) -> Generator[str, None, None]:
        """Generate a response token-by-token.

        Args:
            messages: OpenAI-format message list
                      [{"role": "user"|"assistant"|"system", "content": "..."}].
            stream: If True, yield tokens as they arrive. If False, yield
                    a single string with the complete response.

        Yields:
            Token strings (stream=True) or one full-response string (stream=False).
        """
