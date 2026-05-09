"""Knowledge Base management screen — list, add, delete documents."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from utils.logger import logger


class KnowledgeBaseScreen(QWidget):
    """Screen for managing the global RAG knowledge base.

    Signals:
        back_requested:          Back to Settings.
        add_requested(path):     User chose a file to add.
        delete_requested(name):  User wants to delete a KB file by basename.
    """

    back_requested = Signal()
    add_requested = Signal(str)     # absolute path of source file
    delete_requested = Signal(str)  # basename of file in KB dir

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._kb_dir: Path | None = None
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
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(16, 0, 16, 0)

        btn_back = QPushButton("↩")
        btn_back.setObjectName("btnIcon")
        btn_back.setFixedSize(38, 38)
        btn_back.setToolTip("رجوع / Back")
        btn_back.clicked.connect(self.back_requested)

        title = QLabel("📚  قاعدة المعرفة  /  Knowledge Base")
        title.setObjectName("lblTitle")
        title.setStyleSheet("font-size: 16px;")

        h_layout.addWidget(btn_back)
        h_layout.addSpacing(12)
        h_layout.addWidget(title)
        h_layout.addStretch()

        # ── Action bar ───────────────────────────────────────────────────
        action_bar = QFrame()
        action_bar.setObjectName("newConvBar")
        action_bar.setFixedHeight(52)
        a_layout = QHBoxLayout(action_bar)
        a_layout.setContentsMargins(16, 8, 16, 8)

        self._btn_add = QPushButton("➕  إضافة ملف  /  Add File")
        self._btn_add.setObjectName("btnNewConversation")
        self._btn_add.setFixedHeight(36)
        self._btn_add.clicked.connect(self._on_add)

        self._status_label = QLabel("")
        self._status_label.setObjectName("lblStatus")

        a_layout.addWidget(self._btn_add)
        a_layout.addStretch()
        a_layout.addWidget(self._status_label)

        # ── File list ────────────────────────────────────────────────────
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)

        self._list_container = QWidget()
        self._list_layout = QVBoxLayout(self._list_container)
        self._list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._list_layout.setSpacing(6)
        self._list_layout.setContentsMargins(12, 12, 12, 12)

        self._empty_label = QLabel("لا توجد ملفات في قاعدة المعرفة بعد.\nاضغط «إضافة ملف» للبدء.")
        self._empty_label.setObjectName("lblSubtitle")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._list_layout.addWidget(self._empty_label)

        self._scroll.setWidget(self._list_container)

        # Assemble
        root.addWidget(header)
        root.addWidget(action_bar)
        root.addWidget(self._scroll, stretch=1)

    # ------------------------------------------------------------------ #
    # Internal slots
    # ------------------------------------------------------------------ #

    def _on_add(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "اختر ملفاً / Choose File",
            "",
            "Documents (*.txt *.md *.pdf *.doc *.docx);;All Files (*)",
        )
        if path:
            self.add_requested.emit(path)

    def _on_delete(self, filename: str) -> None:
        from PySide6.QtWidgets import QMessageBox
        box = QMessageBox(self)
        box.setWindowTitle("حذف الملف / Delete File")
        box.setText(f"هل تريد حذف «{filename}» من قاعدة المعرفة؟")
        yes = box.addButton("حذف", QMessageBox.ButtonRole.DestructiveRole)
        box.addButton("إلغاء", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is yes:
            self.delete_requested.emit(filename)

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def load_files(self, kb_dir: Path) -> None:
        """Rebuild the file list from kb_dir."""
        self._kb_dir = kb_dir

        # Clear existing rows (skip empty_label placeholder)
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        supported = {".txt", ".md", ".pdf", ".doc", ".docx"}
        files = sorted(
            [p for p in kb_dir.iterdir() if p.suffix.lower() in supported],
            key=lambda p: p.name.lower(),
        ) if kb_dir.exists() else []

        if not files:
            self._empty_label = QLabel(
                "لا توجد ملفات في قاعدة المعرفة بعد.\nاضغط «إضافة ملف» للبدء."
            )
            self._empty_label.setObjectName("lblSubtitle")
            self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._list_layout.addWidget(self._empty_label)
            return

        for path in files:
            self._list_layout.addWidget(self._make_file_row(path))

    def _make_file_row(self, path: Path) -> QFrame:
        icon_map = {".pdf": "📄", ".txt": "📝", ".md": "📝",
                    ".doc": "📃", ".docx": "📃"}
        icon = icon_map.get(path.suffix.lower(), "📎")

        row = QFrame()
        row.setObjectName("kbFileRow")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(12, 8, 8, 8)
        layout.setSpacing(10)

        size_kb = path.stat().st_size // 1024
        lbl = QLabel(f"{icon}  {path.name}  ({size_kb} KB)")
        lbl.setObjectName("kbFileName")

        btn_del = QPushButton("🗑")
        btn_del.setObjectName("btnCardDelete")
        btn_del.setFixedSize(32, 32)
        btn_del.setToolTip("حذف / Delete")
        btn_del.clicked.connect(lambda: self._on_delete(path.name))

        layout.addWidget(lbl, stretch=1)
        layout.addWidget(btn_del)
        return row

    def set_busy(self, busy: bool) -> None:
        """Disable controls while ingesting."""
        self._btn_add.setEnabled(not busy)

    def show_status(self, msg: str, ok: bool = True) -> None:
        self._status_label.setText(msg)
        self._status_label.setObjectName("lblStatusOk" if ok else "lblStatusErr")
        self._status_label.style().unpolish(self._status_label)
        self._status_label.style().polish(self._status_label)
