"""ConversationListScreen — shows a user's past conversations."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from config.prompts import t
from ui.widgets.conversation_card import ConversationCard


class ConversationListScreen(QWidget):
    """Lists past conversations and lets the user start a new one.

    Signals:
        new_conversation(user_face_id): User wants to start a fresh conversation.
        open_conversation(conversation_id): User wants to resume an existing one.
        logout_requested: User clicked logout (wired in Feature 1).
    """

    new_conversation = Signal(str)
    open_conversation = Signal(int)
    logout_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._user_face_id: str = ""
        self._repository = None
        self._setup_ui()

    # ------------------------------------------------------------------ #
    # Setup
    # ------------------------------------------------------------------ #

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header ──────────────────────────────────────────────────────
        header = QFrame()
        header.setObjectName("convListHeader")
        header.setFixedHeight(54)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 0, 16, 0)

        self._title_label = QLabel(t("conversation_list_title"))
        self._title_label.setObjectName("lblTitle")

        self._logout_btn = QPushButton(t("logout_button"))
        self._logout_btn.setObjectName("btnSecondary")
        self._logout_btn.setFixedWidth(150)
        self._logout_btn.clicked.connect(self._on_logout_clicked)

        header_layout.addWidget(self._title_label)
        header_layout.addStretch()
        header_layout.addWidget(self._logout_btn)

        # ── New conversation button ──────────────────────────────────────
        new_btn_frame = QFrame()
        new_btn_frame.setObjectName("newConvBar")
        new_btn_layout = QHBoxLayout(new_btn_frame)
        new_btn_layout.setContentsMargins(16, 10, 16, 10)

        self._new_btn = QPushButton(t("new_conversation_btn"))
        self._new_btn.setObjectName("btnNewConversation")
        self._new_btn.setFixedHeight(42)
        self._new_btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._new_btn.clicked.connect(self._on_new_clicked)

        new_btn_layout.addWidget(self._new_btn)

        # ── Conversation list ────────────────────────────────────────────
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)

        self._list_container = QWidget()
        self._list_layout = QVBoxLayout(self._list_container)
        self._list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._list_layout.setSpacing(6)
        self._list_layout.setContentsMargins(16, 12, 16, 12)

        self._empty_label = QLabel(t("no_conversations"))
        self._empty_label.setObjectName("lblStatus")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setWordWrap(True)
        self._list_layout.addWidget(self._empty_label)

        self._scroll.setWidget(self._list_container)

        root.addWidget(header)
        root.addWidget(new_btn_frame)
        root.addWidget(self._scroll, stretch=1)

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def load_user(self, user_face_id: str, repository) -> None:
        """Populate the list with conversations belonging to this user.

        Args:
            user_face_id: The logged-in user's identifier (name used as ID).
            repository: ConversationRepository instance.
        """
        self._user_face_id = user_face_id
        self._repository = repository
        self._title_label.setText(f"{t('conversation_list_title')}  —  {user_face_id}")
        self._refresh_list()

    def _refresh_list(self) -> None:
        """Clear and rebuild the card list from the DB."""
        # Remove all existing cards
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if self._repository is None:
            return

        records = self._repository.list_conversations(self._user_face_id)

        if not records:
            lbl = QLabel(t("no_conversations"))
            lbl.setObjectName("lblStatus")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setWordWrap(True)
            self._list_layout.addWidget(lbl)
            return

        for record in records:
            card = ConversationCard(record)
            card.open_requested.connect(self.open_conversation)
            card.delete_requested.connect(self._on_delete_requested)
            self._list_layout.addWidget(card)

    # ------------------------------------------------------------------ #
    # Slots
    # ------------------------------------------------------------------ #

    def _on_new_clicked(self) -> None:
        self.new_conversation.emit(self._user_face_id)

    def _on_logout_clicked(self) -> None:
        self.logout_requested.emit()

    def _on_delete_requested(self, conversation_id: int) -> None:
        """Ask for confirmation before deleting a conversation."""
        box = QMessageBox(self)
        box.setWindowTitle(t("delete_confirm_title"))
        box.setText(t("delete_confirm_msg"))
        yes_btn = box.addButton(t("delete_yes"), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(t("delete_no"), QMessageBox.ButtonRole.RejectRole)
        box.exec()

        if box.clickedButton() is yes_btn:
            try:
                self._repository.delete_conversation(conversation_id)
            except Exception:
                pass
            self._refresh_list()
