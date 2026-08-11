"""Chat screen — main conversational interface."""

from __future__ import annotations

from pathlib import Path
from typing import Dict

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QScroller,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ui.widgets.chat_bubble import ChatBubble
from ui.widgets.file_attachment_chip import FileAttachmentChip
from ui.widgets.on_screen_keyboard import OnScreenKeyboard


class ChatScreen(QWidget):
    """Full chat interface: message history, text input, and mode indicator.

    Signals:
        send_message(text):   User submitted a message (text or voice transcript).
        show_settings:        Settings button clicked.
        voice_pressed:        Push-to-talk button pressed.
        voice_released:       Push-to-talk button released.
    """

    send_message = Signal(str)
    show_settings = Signal()
    logout_requested = Signal()
    voice_pressed = Signal()
    voice_released = Signal()
    analyze_files_requested = Signal(list)   # list[Path]
    docs_only_toggled = Signal(bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._current_bubble: ChatBubble | None = None
        self._attached_files: Dict[str, Path] = {}   # str(path) → Path
        self._docs_only_active: bool = False
        self._setup_ui()

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header ──────────────────────────────────────────────────────
        header = QFrame()
        header.setFixedHeight(46)
        header.setStyleSheet(
            "QFrame { background-color: #0d1320; border-bottom: 1px solid #1e2d45; }"
        )
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(10, 0, 10, 0)
        header_layout.setSpacing(6)

        self._user_label = QLabel("CyberGuard Assistant")
        self._user_label.setObjectName("lblTitle")
        self._user_label.setStyleSheet("font-size: 13px;")

        self._mode_badge = QLabel("● Online")
        self._mode_badge.setObjectName("badgeOnline")

        btn_settings = QPushButton("⚙")
        btn_settings.setObjectName("btnIcon")
        btn_settings.setFixedSize(34, 34)
        btn_settings.setToolTip("الإعدادات / Settings")
        btn_settings.clicked.connect(self.show_settings)

        btn_logout = QPushButton("خروج")
        btn_logout.setObjectName("btnLogout")
        btn_logout.setFixedHeight(30)
        btn_logout.setMinimumWidth(54)
        btn_logout.setToolTip("تسجيل الخروج / Logout")
        btn_logout.clicked.connect(self.logout_requested)

        self._btn_docs_only = QPushButton("📄 وثائق")
        self._btn_docs_only.setObjectName("btnDocsOnlyOff")
        self._btn_docs_only.setFixedHeight(28)
        self._btn_docs_only.setToolTip("تفعيل وضع الإجابة من الوثائق فقط / Docs-only mode")
        self._btn_docs_only.clicked.connect(self._on_toggle_docs_only)

        header_layout.addWidget(self._user_label)
        header_layout.addStretch()
        header_layout.addWidget(self._btn_docs_only)
        header_layout.addWidget(self._mode_badge)
        header_layout.addWidget(btn_settings)
        header_layout.addWidget(btn_logout)

        # ── Chat area ────────────────────────────────────────────────────
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)

        # Kinetic touch scrolling on the viewport — enables natural
        # flick-to-scroll on the RPi touchscreen without changing wheel/scrollbar.
        QScroller.grabGesture(
            self._scroll.viewport(),
            QScroller.ScrollerGestureType.TouchGesture,
        )

        self._chat_container = QWidget()
        self._chat_layout = QVBoxLayout(self._chat_container)
        self._chat_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._chat_layout.setSpacing(4)
        self._chat_layout.setContentsMargins(8, 12, 8, 12)

        self._scroll.setWidget(self._chat_container)

        # ── "Jump to latest" pill — only visible when scrolled up ──────
        self._btn_jump_latest = QPushButton("↓ الأحدث", self._scroll.viewport())
        self._btn_jump_latest.setObjectName("btnJumpLatest")
        self._btn_jump_latest.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_jump_latest.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._btn_jump_latest.setFixedSize(96, 28)
        self._btn_jump_latest.clicked.connect(self._on_jump_latest)
        self._btn_jump_latest.hide()

        # Follow-bottom flag: when True, scrolling jumps to max as soon as
        # the range grows (i.e., as soon as the new bubble is laid out).
        # This solves the race where bar.maximum() is stale immediately
        # after addWidget().
        self._follow_bottom = True
        vbar = self._scroll.verticalScrollBar()
        vbar.rangeChanged.connect(self._on_range_changed)
        vbar.valueChanged.connect(self._on_scroll_moved)

        # ── Thinking indicator ──────────────────────────────────────────
        self._thinking_label = QLabel("⏳  جارٍ التفكير…")
        self._thinking_label.setObjectName("lblStatus")
        self._thinking_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self._thinking_label.setContentsMargins(20, 4, 0, 4)
        self._thinking_label.hide()

        # ── Attachment bar ───────────────────────────────────────────────
        self._attach_bar = QFrame()
        self._attach_bar.setObjectName("attachBar")
        self._attach_bar.setFixedHeight(48)
        attach_bar_layout = QHBoxLayout(self._attach_bar)
        attach_bar_layout.setContentsMargins(12, 4, 12, 4)
        attach_bar_layout.setSpacing(8)

        self._chips_layout = QHBoxLayout()
        self._chips_layout.setSpacing(6)
        self._chips_layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        self._btn_analyze = QPushButton("🔍  تحليل الملفات / Analyze")
        self._btn_analyze.setObjectName("btnAnalyze")
        self._btn_analyze.setFixedHeight(32)
        self._btn_analyze.clicked.connect(self._on_analyze)
        self._btn_analyze.hide()

        attach_bar_layout.addLayout(self._chips_layout, stretch=1)
        attach_bar_layout.addWidget(self._btn_analyze)
        self._attach_bar.hide()

        # ── Ingest progress bar ──────────────────────────────────────────
        self._ingest_progress = QProgressBar()
        self._ingest_progress.setObjectName("ingestProgress")
        self._ingest_progress.setFixedHeight(6)
        self._ingest_progress.setTextVisible(False)
        self._ingest_progress.hide()

        # ── Input area ───────────────────────────────────────────────────
        input_frame = QFrame()
        input_frame.setStyleSheet(
            "QFrame { background-color: #0d1320; border-top: 1px solid #1e2d45; }"
        )
        input_frame.setFixedHeight(54)
        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(8, 8, 8, 8)
        input_layout.setSpacing(6)

        self._voice_btn = QPushButton("🎙 تحدث")
        self._voice_btn.setObjectName("btnVoice")
        self._voice_btn.setFixedHeight(36)
        self._voice_btn.setMinimumWidth(74)
        self._voice_btn.setToolTip("اضغط مع الاستمرار للتحدث / Hold to talk")
        self._voice_btn.pressed.connect(self.voice_pressed)
        self._voice_btn.released.connect(self.voice_released)

        self._attach_btn = QPushButton("📎 ملف")
        self._attach_btn.setObjectName("btnAttach")
        self._attach_btn.setFixedHeight(36)
        self._attach_btn.setMinimumWidth(66)
        self._attach_btn.setToolTip("إرفاق ملف / Attach file")
        self._attach_btn.clicked.connect(self._on_attach)

        self._text_input = QLineEdit()
        self._text_input.setPlaceholderText("اكتب رسالتك…  /  Type your message…")
        self._text_input.returnPressed.connect(self._on_send)

        self._send_btn = QPushButton("إرسال ➤")
        self._send_btn.setFixedWidth(84)
        self._send_btn.clicked.connect(self._on_send)

        input_layout.addWidget(self._voice_btn)
        input_layout.addWidget(self._attach_btn)
        input_layout.addWidget(self._text_input)
        input_layout.addWidget(self._send_btn)

        # ── On-screen keyboard ─────────────────────────────────────────
        # Docked at the bottom; auto-shows when the text input gets focus.
        # Chat scroll (stretch=1) shrinks to make room, keeping the input
        # visible above the keyboard.
        self._osk = OnScreenKeyboard(self)
        self._osk.attach(self._text_input)

        # Assemble
        root.addWidget(header)
        root.addWidget(self._scroll, stretch=1)
        root.addWidget(self._thinking_label)
        root.addWidget(self._attach_bar)
        root.addWidget(self._ingest_progress)
        root.addWidget(input_frame)
        root.addWidget(self._osk)

    # ------------------------------------------------------------------ #
    # Internal slots
    # ------------------------------------------------------------------ #

    def _on_send(self) -> None:
        text = self._text_input.text().strip()
        if text:
            self._text_input.clear()
            self.send_message.emit(text)

    def _on_toggle_docs_only(self) -> None:
        self._docs_only_active = not self._docs_only_active
        if self._docs_only_active:
            self._btn_docs_only.setText("📄✓ وثائق")
            self._btn_docs_only.setObjectName("btnDocsOnlyOn")
        else:
            self._btn_docs_only.setText("📄 وثائق")
            self._btn_docs_only.setObjectName("btnDocsOnlyOff")
        self._btn_docs_only.style().unpolish(self._btn_docs_only)
        self._btn_docs_only.style().polish(self._btn_docs_only)
        self.docs_only_toggled.emit(self._docs_only_active)

    def _on_attach(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "إرفاق ملفات / Attach Files",
            "",
            "Documents (*.txt *.md *.pdf *.doc *.docx);;All Files (*)",
        )
        for p in paths:
            self._add_chip(Path(p))

    def _add_chip(self, path: Path) -> None:
        key = str(path)
        if key in self._attached_files:
            return
        self._attached_files[key] = path
        chip = FileAttachmentChip(path, self)
        chip.remove_requested.connect(self._remove_chip)
        self._chips_layout.addWidget(chip)
        self._attach_bar.show()
        self._btn_analyze.show()

    def _remove_chip(self, key: str) -> None:
        self._attached_files.pop(key, None)
        for i in range(self._chips_layout.count()):
            item = self._chips_layout.itemAt(i)
            if item and item.widget():
                chip = item.widget()
                if hasattr(chip, "file_path") and str(chip.file_path) == key:
                    self._chips_layout.takeAt(i)
                    chip.deleteLater()
                    break
        if not self._attached_files:
            self._attach_bar.hide()
            self._btn_analyze.hide()

    def _on_analyze(self) -> None:
        if self._attached_files:
            self.analyze_files_requested.emit(list(self._attached_files.values()))

    # Scroll ----------------------------------------------------------------

    _AT_BOTTOM_TOLERANCE_PX = 40

    def _is_at_bottom(self) -> bool:
        bar = self._scroll.verticalScrollBar()
        return (bar.maximum() - bar.value()) <= self._AT_BOTTOM_TOLERANCE_PX

    def _scroll_to_bottom(self) -> None:
        """Force scroll to the latest message and re-enable follow mode."""
        self._follow_bottom = True
        bar = self._scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _scroll_to_bottom_if_following(self, was_at_bottom: bool) -> None:
        """Mark follow mode so the next rangeChanged jumps to bottom.

        Prevents new tokens from yanking the user back down while they
        scroll up to re-read earlier messages.
        """
        self._follow_bottom = was_at_bottom

    def _on_range_changed(self, _min: int, _max: int) -> None:
        """Fires when content grows — if we were following, stay at bottom."""
        if self._follow_bottom:
            bar = self._scroll.verticalScrollBar()
            self._suppress_user_scroll_event = True
            bar.setValue(bar.maximum())
            self._suppress_user_scroll_event = False

    def _on_scroll_moved(self, _value: int) -> None:
        """Distinguish user drags from programmatic jumps.

        User drag → recompute follow flag.
        Programmatic jump (from _on_range_changed) → skip.
        """
        if getattr(self, "_suppress_user_scroll_event", False):
            self._update_jump_button()
            return
        self._follow_bottom = self._is_at_bottom()
        self._update_jump_button()

    def _on_jump_latest(self) -> None:
        self._scroll_to_bottom()
        self._btn_jump_latest.hide()

    def _update_jump_button(self) -> None:
        if self._is_at_bottom():
            self._btn_jump_latest.hide()
        else:
            self._position_jump_button()
            self._btn_jump_latest.show()
            self._btn_jump_latest.raise_()

    def _position_jump_button(self) -> None:
        vp = self._scroll.viewport()
        x = (vp.width() - self._btn_jump_latest.width()) // 2
        y = vp.height() - self._btn_jump_latest.height() - 8
        self._btn_jump_latest.move(max(0, x), max(0, y))

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if self._btn_jump_latest.isVisible():
            self._position_jump_button()

    # ------------------------------------------------------------------ #
    # Public API (called by MainWindow / workers)
    # ------------------------------------------------------------------ #

    def set_user_name(self, name: str) -> None:
        """Show the logged-in user's name in the header."""
        self._user_label.setText(f"مرحباً، {name}  👤")

    def set_mode(self, mode: str) -> None:
        """Update the Online/Offline badge. mode: 'online' | 'offline'."""
        if mode == "online":
            self._mode_badge.setText("● Online")
            self._mode_badge.setObjectName("badgeOnline")
        else:
            self._mode_badge.setText("● Offline")
            self._mode_badge.setObjectName("badgeOffline")
        self._mode_badge.style().unpolish(self._mode_badge)
        self._mode_badge.style().polish(self._mode_badge)

    def add_user_message(self, text: str) -> None:
        """Add a user bubble to the chat. Always follows the latest — the
        user just sent this, so they expect to see it."""
        bubble = ChatBubble(text, "user")
        self._chat_layout.addWidget(bubble)
        self._current_bubble = None
        self._scroll_to_bottom()

    def start_assistant_message(self) -> None:
        """Create an empty assistant bubble (ready for streaming)."""
        was_following = self._is_at_bottom()
        bubble = ChatBubble("", "assistant")
        self._chat_layout.addWidget(bubble)
        self._current_bubble = bubble
        self._scroll_to_bottom_if_following(was_following)

    def append_token(self, token: str) -> None:
        """Append a streamed token to the current assistant bubble."""
        if self._current_bubble is None:
            return
        was_following = self._is_at_bottom()
        self._current_bubble.append_token(token)
        self._scroll_to_bottom_if_following(was_following)

    def finish_assistant_message(self) -> None:
        """Mark streaming as complete."""
        self._current_bubble = None

    def set_thinking(self, active: bool) -> None:
        """Show / hide the thinking indicator."""
        self._thinking_label.setVisible(active)
        self._send_btn.setEnabled(not active)
        self._text_input.setEnabled(not active)

    def set_voice_listening(self, active: bool) -> None:
        """Highlight the mic button while recording."""
        if active:
            self._voice_btn.setText("🎙 أستمع…")
            self._voice_btn.setStyleSheet(
                "QPushButton { background: #cc0000; border: 1px solid #ff4444; color: #fff; }"
            )
        else:
            self._voice_btn.setText("🎙 تحدث")
            self._voice_btn.setStyleSheet("")

    def set_voice_enabled(self, enabled: bool) -> None:
        """Enable or disable PTT button (disabled while TTS is speaking)."""
        self._voice_btn.setEnabled(enabled)
        if not enabled:
            self._voice_btn.setToolTip("جارٍ التحدث… / Speaking…")
        else:
            self._voice_btn.setToolTip("اضغط مع الاستمرار للتحدث / Hold to talk")

    def show_error(self, msg: str) -> None:
        """Add an inline error notice to the chat."""
        label = QLabel(f"⚠  {msg}")
        label.setObjectName("lblStatusErr")
        label.setWordWrap(True)
        label.setContentsMargins(8, 4, 8, 4)
        self._chat_layout.addWidget(label)
        self._scroll_to_bottom()

    def load_conversation(self, messages: list) -> None:
        """Render a list of past messages (dicts with 'role' and 'content').

        Clears the current view first so it can be used for resumed sessions.

        Args:
            messages: Ordered list of {'role': str, 'content': str} dicts.
        """
        self.clear_chat()
        for msg in messages:
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role == "user":
                self.add_user_message(content)
            elif role == "assistant":
                bubble = ChatBubble(content, "assistant")
                self._chat_layout.addWidget(bubble)
        self._scroll_to_bottom()

    def clear_chat(self) -> None:
        """Remove all chat bubbles."""
        while self._chat_layout.count():
            item = self._chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._current_bubble = None
        # Reset docs-only toggle so each new conversation starts fresh
        if self._docs_only_active:
            self._docs_only_active = False
            self._btn_docs_only.setText("📄 وثائق")
            self._btn_docs_only.setObjectName("btnDocsOnlyOff")
            self._btn_docs_only.style().unpolish(self._btn_docs_only)
            self._btn_docs_only.style().polish(self._btn_docs_only)

    @property
    def docs_only_active(self) -> bool:
        return self._docs_only_active

    def set_ingest_progress(self, current: int, total: int) -> None:
        """Update the ingest progress bar (shown while DocumentIngestWorker runs)."""
        self._ingest_progress.setMaximum(total)
        self._ingest_progress.setValue(current)
        self._ingest_progress.show()

    def finish_ingest(self, chunks: int) -> None:
        """Hide progress bar and clear chips after successful ingest."""
        self._ingest_progress.hide()
        self._ingest_progress.setValue(0)
        for key in list(self._attached_files.keys()):
            self._remove_chip(key)
        self._attached_files.clear()
        self._attach_bar.hide()
        self._btn_analyze.hide()
        msg = f"✅  تم تحليل الملفات ({chunks} مقطع) / Files analyzed ({chunks} chunks)"
        label = QLabel(msg)
        label.setObjectName("lblStatusOk")
        label.setWordWrap(True)
        label.setContentsMargins(8, 4, 8, 4)
        self._chat_layout.addWidget(label)
        self._scroll_to_bottom()

    @property
    def attached_files(self) -> list:
        return list(self._attached_files.values())
