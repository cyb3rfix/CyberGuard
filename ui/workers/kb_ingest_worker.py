"""QThread worker that ingests a single file into the global knowledge base."""

from __future__ import annotations

import shutil
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from utils.logger import logger


class KBIngestWorker(QThread):
    """Copy a file to KB_DIR and ingest it via RAGRetriever.

    Signals:
        done(chunks): Total chunks ingested.
        error(msg):   Emitted on failure.
    """

    done = Signal(int)
    error = Signal(str)

    def __init__(self, src_path: Path, kb_dir: Path, retriever, parent=None) -> None:
        super().__init__(parent)
        self._src = src_path
        self._kb_dir = kb_dir
        self._retriever = retriever

    def run(self) -> None:
        try:
            dest = self._kb_dir / self._src.name
            if dest != self._src:
                shutil.copy2(self._src, dest)
            n = self._retriever.ingest_file(dest, replace=True)
            logger.info(f"KBIngestWorker: ingested '{dest.name}' — {n} chunks")
            self.done.emit(n)
        except Exception as exc:
            logger.error(f"KBIngestWorker: {exc}", exc_info=True)
            self.error.emit(str(exc))
