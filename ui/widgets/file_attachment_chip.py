"""Chip widget representing an attached file waiting to be ingested."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget


class FileAttachmentChip(QWidget):
    """Compact chip showing filename with an ✕ remove button.

    Signals:
        remove_requested(path): Emitted when the user clicks ✕.
    """

    remove_requested = Signal(str)

    def __init__(self, path: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._path = path
        self._setup_ui()

    def _setup_ui(self) -> None:
        self.setObjectName("fileChip")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 4, 4)
        layout.setSpacing(6)

        icon_map = {
            ".pdf": "📄",
            ".txt": "📝",
            ".md": "📝",
            ".doc": "📃",
            ".docx": "📃",
        }
        icon = icon_map.get(self._path.suffix.lower(), "📎")

        name_label = QLabel(f"{icon} {self._path.name}")
        name_label.setObjectName("chipLabel")
        name_label.setMaximumWidth(200)

        btn_remove = QPushButton("✕")
        btn_remove.setObjectName("btnChipRemove")
        btn_remove.setFixedSize(20, 20)
        btn_remove.clicked.connect(lambda: self.remove_requested.emit(str(self._path)))

        layout.addWidget(name_label)
        layout.addWidget(btn_remove)

    @property
    def file_path(self) -> Path:
        return self._path
