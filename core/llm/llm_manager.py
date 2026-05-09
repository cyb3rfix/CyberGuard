"""LLM Manager — unified interface, mode switching, settings persistence."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Generator

from config import settings
from core.llm.base_llm import BaseLLM
from core.llm.offline_llm import OfflineLLM
from core.llm.online_llm import OnlineLLM
from utils.logger import logger

_SETTINGS_FILE = settings.BASE_DIR / "settings.json"


class LLMManager:
    """Unified LLM interface with offline/online switching.

    Mode is persisted to settings.json so it survives restarts.
    prepare() loads the required backend(s).
    """

    def __init__(self, mode: str | None = None) -> None:
        saved = self._load_mode()
        self._mode = mode or saved or settings.LLM_MODE
        self._offline = OfflineLLM()
        self._online = OnlineLLM(offline_llm=self._offline)

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #

    @staticmethod
    def _load_mode() -> str | None:
        try:
            data = json.loads(_SETTINGS_FILE.read_text())
            return data.get("llm_mode")
        except (FileNotFoundError, json.JSONDecodeError):
            return None

    def _save_mode(self) -> None:
        try:
            data: dict = {}
            if _SETTINGS_FILE.exists():
                try:
                    data = json.loads(_SETTINGS_FILE.read_text())
                except json.JSONDecodeError:
                    pass
            data["llm_mode"] = self._mode
            _SETTINGS_FILE.write_text(json.dumps(data, indent=2))
        except Exception as exc:
            logger.warning(f"Could not save settings.json: {exc}")

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    @property
    def is_ready(self) -> bool:
        """True if at least one backend can serve requests."""
        return self._online.is_ready or self._offline.is_ready

    def prepare(self) -> None:
        """Load the active backend(s).

        Always loads OfflineLLM if model file exists (needed for Tier 3
        fallback even in online mode).
        """
        if settings.OFFLINE_LLM_PATH.exists():
            try:
                self._offline.prepare()
            except Exception as exc:
                logger.warning(f"Could not load offline LLM: {exc}")
        else:
            logger.info("Offline LLM model file not found — skipping offline load")

        if self._mode == "online" and settings.GROQ_API_KEY:
            self._online.prepare()

        logger.info(f"LLMManager ready — mode={self._mode}")

    # ------------------------------------------------------------------ #
    # Mode control
    # ------------------------------------------------------------------ #

    @property
    def mode(self) -> str:
        return self._mode

    def set_mode(self, mode: str, persist: bool = True) -> None:
        """Switch between 'offline' and 'online' without restarting.

        Args:
            mode: 'offline' or 'online'.
            persist: Save choice to settings.json if True.
        """
        if mode not in ("offline", "online"):
            raise ValueError(f"mode must be 'offline' or 'online', got '{mode}'")

        self._mode = mode

        if mode == "online" and not self._online.is_ready and settings.GROQ_API_KEY:
            self._online.prepare()

        if persist:
            self._save_mode()

        logger.info(f"LLMManager mode → {mode}")

    # ------------------------------------------------------------------ #
    # Generation
    # ------------------------------------------------------------------ #

    def generate(
        self,
        messages: list[dict],
        stream: bool = True,
    ) -> Generator[str, None, None]:
        """Generate a response using the active backend.

        Args:
            messages: OpenAI-format message list.
            stream: Yield tokens if True, else yield one string.

        Yields:
            Token strings.
        """
        if self._mode == "online" and self._online.is_ready:
            yield from self._online.generate(messages, stream=stream)
        elif self._offline.is_ready:
            yield from self._offline.generate(messages, stream=stream)
        else:
            logger.error("LLMManager: no backend available")
            yield (
                "⚠️ لا يتوفر نموذج لغوي جاهز.\n\n"
                "• للوضع السحابي: تحقق من اتصال الإنترنت ومفتاح GROQ_API_KEY.\n"
                "• للوضع المحلي: حمّل ملف GGUF إلى data/models/llm/ "
                "ثم أعد تشغيل التطبيق."
            )

    def generate_text(self, messages: list[dict]) -> str:
        """Convenience wrapper — collect all tokens into a single string."""
        return "".join(self.generate(messages, stream=False))

    @property
    def active_model_name(self) -> str:
        """Return a human-readable label for the currently active model."""
        if self._mode == "online" and self._online.is_ready:
            return self._online.current_model
        return settings.OFFLINE_LLM_PATH.name
