"""Document loader and text chunker for the RAG knowledge base."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

from config import settings
from utils.logger import logger
from utils.text_utils import detect_language


@dataclass
class Chunk:
    """A single text chunk with provenance metadata."""

    text: str
    source: str          # filename (basename)
    chunk_index: int
    language: str        # 'ar' or 'en'
    char_start: int
    char_end: int

    @property
    def doc_id(self) -> str:
        """Stable unique ID for ChromaDB."""
        return f"{self.source}_{self.chunk_index}"

    def to_metadata(self) -> dict:
        return {
            "source": self.source,
            "chunk_index": self.chunk_index,
            "language": self.language,
            "char_start": self.char_start,
            "char_end": self.char_end,
        }


class DocumentLoader:
    """Loads text files and splits them into overlapping chunks.

    Supported formats: .txt, .md  (PDF support via optional pypdf).
    Chunking respects sentence boundaries where possible.
    """

    def __init__(
        self,
        chunk_size: int = settings.CHUNK_SIZE,
        overlap: int = settings.CHUNK_OVERLAP,
    ) -> None:
        self._chunk_size = chunk_size
        self._overlap = overlap

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def load_file(self, path: Path) -> List[Chunk]:
        """Load a single file and return its chunks.

        Args:
            path: Path to a .txt, .md, or .pdf file.

        Returns:
            List of Chunk objects.
        """
        text = self._read(path)
        if not text.strip():
            logger.warning(f"Empty file skipped: {path}")
            return []

        chunks = self._split(text)
        source = path.name
        lang = detect_language(text)

        result = []
        for i, (start, end) in enumerate(chunks):
            result.append(Chunk(
                text=text[start:end],
                source=source,
                chunk_index=i,
                language=lang,
                char_start=start,
                char_end=end,
            ))

        logger.debug(f"Loaded '{path.name}' → {len(result)} chunks")
        return result

    def load_directory(self, directory: Path) -> List[Chunk]:
        """Load all supported files in a directory (non-recursive).

        Args:
            directory: Path to directory containing knowledge-base files.

        Returns:
            Flat list of chunks from all files.
        """
        all_chunks: List[Chunk] = []
        supported = {".txt", ".md", ".pdf"}

        for p in sorted(directory.iterdir()):
            if p.is_file() and p.suffix.lower() in supported:
                all_chunks.extend(self.load_file(p))

        logger.info(f"DocumentLoader: {len(all_chunks)} total chunks from {directory}")
        return all_chunks

    # ------------------------------------------------------------------ #
    # Internal
    # ------------------------------------------------------------------ #

    def _read(self, path: Path) -> str:
        suffix = path.suffix.lower()
        if suffix in (".txt", ".md"):
            return path.read_text(encoding="utf-8", errors="replace")
        if suffix == ".pdf":
            return self._read_pdf(path)
        raise ValueError(f"Unsupported file type: {suffix}")

    @staticmethod
    def _read_pdf(path: Path) -> str:
        try:
            from pypdf import PdfReader  # type: ignore[import]
        except ImportError as exc:
            raise RuntimeError(
                "مكتبة pypdf غير مثبتة — نفّذ: pip install pypdf"
            ) from exc

        reader = PdfReader(str(path))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        if not text.strip():
            logger.warning(
                f"PDF '{path.name}' لا يحتوي على نص قابل للاستخراج "
                "(قد يكون مسحاً ضوئياً/صورة)"
            )
        return text

    def _split(self, text: str) -> List[tuple[int, int]]:
        """Return (start, end) index pairs for each chunk."""
        # Split on sentence-ending punctuation + blank lines
        sentence_ends = [
            m.end() for m in re.finditer(r"(?<=[.!?،؟])\s+|\n{2,}", text)
        ]

        chunks: List[tuple[int, int]] = []
        pos = 0
        text_len = len(text)

        while pos < text_len:
            end = min(pos + self._chunk_size, text_len)

            # Prefer to break at a sentence boundary within the window
            if end < text_len:
                candidates = [s for s in sentence_ends if pos < s <= end]
                if candidates:
                    end = candidates[-1]

            chunks.append((pos, end))

            # Next chunk starts with overlap
            next_start = end - self._overlap
            pos = next_start if next_start > pos else end  # guard against infinite loop

        return chunks
