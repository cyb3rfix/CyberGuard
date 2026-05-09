"""ChatWorker — runs ConversationService.chat() in a QThread, streams tokens."""

from __future__ import annotations

from PySide6.QtCore import QThread, Signal


class ChatWorker(QThread):
    """One-shot worker: created per message, emits tokens, then deleteLater.

    Signals:
        token_ready(str):  Each streamed token from the LLM.
        finished():        Emitted when generation completes (success or error).
        error(str):        Emitted on exception before finished().
    """

    token_ready = Signal(str)
    # Named 'done' to avoid shadowing QThread's built-in 'finished' signal
    # (which Qt emits automatically when run() returns and triggers deleteLater).
    done = Signal()
    error = Signal(str)

    def __init__(self, service, message: str, parent=None) -> None:
        super().__init__(parent)
        self._service = service
        self._message = message

    def run(self) -> None:
        try:
            for token in self._service.chat(self._message, stream=True):
                self.token_ready.emit(token)
        except Exception as exc:
            self.error.emit(str(exc))
        finally:
            self.done.emit()
