"""ChatBubble widget — single chat message (user or assistant)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget


class ChatBubble(QWidget):
    """A single chat message displayed as a rounded bubble.

    User messages align right; assistant messages align left.
    Supports streaming: call append_token() to extend the text.
    """

    def __init__(self, text: str, role: str, parent=None) -> None:
        super().__init__(parent)
        self._role = role
        self._full_text: list[str] = [text]

        self._setup_ui()
        self._apply_text()

    def _setup_ui(self) -> None:
        outer = QHBoxLayout(self)
        outer.setContentsMargins(8, 4, 8, 4)

        self._frame = QFrame()
        self._frame.setObjectName("bubbleUser" if self._role == "user" else "bubbleAssistant")
        self._frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self._frame.setMaximumWidth(680)

        inner = QVBoxLayout(self._frame)
        inner.setContentsMargins(12, 8, 12, 8)
        inner.setSpacing(2)

        self._role_label = QLabel("أنت" if self._role == "user" else "CyberGuard")
        self._role_label.setObjectName("bubbleRole")

        self._text_label = QLabel()
        self._text_label.setObjectName("bubbleText")
        self._text_label.setWordWrap(True)
        self._text_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        inner.addWidget(self._role_label)
        inner.addWidget(self._text_label)

        if self._role == "user":
            outer.addStretch()
            outer.addWidget(self._frame)
        else:
            outer.addWidget(self._frame)
            outer.addStretch()

    def _apply_text(self) -> None:
        text = "".join(self._full_text)
        self._text_label.setText(text)

        # Automatic RTL/LTR based on leading Arabic characters
        arabic_chars = sum(1 for c in text[:50] if "؀" <= c <= "ۿ")
        if arabic_chars > len(text[:50]) * 0.3:
            self._text_label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        else:
            self._text_label.setLayoutDirection(Qt.LayoutDirection.LeftToRight)

    def append_token(self, token: str) -> None:
        """Append a streamed token and refresh the label."""
        self._full_text.append(token)
        self._apply_text()

    @property
    def text(self) -> str:
        return "".join(self._full_text)
