"""ConversationCard widget — one entry in the conversation list."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from core.storage.conversation_repository import ConversationRecord


class ConversationCard(QFrame):
    """Displays a single conversation summary with an open and a delete action.

    Signals:
        open_requested(conversation_id): Emitted when the card body is clicked.
        delete_requested(conversation_id): Emitted when the delete button is clicked.
    """

    open_requested = Signal(int)
    delete_requested = Signal(int)

    def __init__(self, record: ConversationRecord, parent=None) -> None:
        super().__init__(parent)
        self._id = record.id
        self._setup_ui(record)

    def _setup_ui(self, record: ConversationRecord) -> None:
        self.setObjectName("conversationCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 10, 10)
        layout.setSpacing(10)

        # ── Text block ──────────────────────────────────────────────────
        text_col = QVBoxLayout()
        text_col.setSpacing(3)

        title = QLabel(record.title)
        title.setObjectName("cardTitle")

        # Format timestamp: support both str and datetime.datetime
        dt_raw = record.updated_at or record.created_at
        if dt_raw is None:
            dt_str = ""
        elif hasattr(dt_raw, "strftime"):
            dt_str = dt_raw.strftime("%Y-%m-%d %H:%M")
        else:
            dt_str = str(dt_raw)[:16]
        date_lbl = QLabel(dt_str)
        date_lbl.setObjectName("cardDate")

        text_col.addWidget(title)
        text_col.addWidget(date_lbl)

        # ── Delete button ───────────────────────────────────────────────
        btn_delete = QPushButton("🗑")
        btn_delete.setObjectName("btnCardDelete")
        btn_delete.setFixedSize(34, 34)
        btn_delete.setToolTip("حذف / Delete")
        btn_delete.clicked.connect(lambda: self.delete_requested.emit(self._id))

        layout.addLayout(text_col, stretch=1)
        layout.addWidget(btn_delete, alignment=Qt.AlignmentFlag.AlignVCenter)

    def mousePressEvent(self, event) -> None:
        """Open the conversation when the card body is clicked."""
        self.open_requested.emit(self._id)
        super().mousePressEvent(event)
