"""QThread worker that chunks, embeds, and stores attached documents."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import QThread, Signal

from utils.logger import logger


class DocumentIngestWorker(QThread):
    """Ingests a list of files into a per-conversation VectorStore.

    Signals:
        progress(current, total): Emitted after each file is processed.
        done(int):                Emitted with total chunks ingested.
        error(str):               Emitted on any unrecoverable failure.
    """

    progress = Signal(int, int)
    done = Signal(int)
    error = Signal(str)

    def __init__(
        self,
        paths: List[Path],
        conversation_id: int,
        embedding_service,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._paths = list(paths)
        self._conversation_id = conversation_id
        self._embedding_service = embedding_service

    def run(self) -> None:
        try:
            from core.rag.document_loader import DocumentLoader
            from core.rag.vector_store import VectorStore

            store = VectorStore.for_conversation(self._conversation_id)
            store.prepare()
            loader = DocumentLoader()

            total_chunks = 0
            for idx, path in enumerate(self._paths, start=1):
                chunks = loader.load_file(path)
                if chunks:
                    texts = [c.text for c in chunks]
                    embeddings = self._embedding_service.encode(texts)
                    store.add_chunks(chunks, embeddings)
                    total_chunks += len(chunks)
                self.progress.emit(idx, len(self._paths))
                logger.info(
                    f"DocumentIngestWorker: ingested '{path.name}' "
                    f"({len(chunks)} chunks)"
                )

            self.done.emit(total_chunks)

        except Exception as exc:
            logger.error(f"DocumentIngestWorker: {exc}", exc_info=True)
            self.error.emit(str(exc))
