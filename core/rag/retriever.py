"""RAG Retriever — ties together embeddings, vector store, and prompt building."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from config import settings
from core.rag.document_loader import DocumentLoader
from core.rag.embeddings import EmbeddingService
from core.rag.vector_store import VectorStore
from utils.logger import logger
from utils.text_utils import detect_language


class RAGRetriever:
    """High-level interface for retrieval-augmented generation.

    Typical usage:
        retriever = RAGRetriever()
        retriever.prepare()
        retriever.ingest_directory(Path("data/knowledge_base"))
        prompt = retriever.build_rag_prompt("What is CyberGuard?", system_prompt)
    """

    def __init__(
        self,
        embedding_service: Optional[EmbeddingService] = None,
        vector_store: Optional[VectorStore] = None,
        top_k: int = settings.TOP_K,
    ) -> None:
        self._embeddings = embedding_service or EmbeddingService()
        self._store = vector_store or VectorStore()
        self._top_k = top_k
        self._loader = DocumentLoader()

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def prepare(self) -> None:
        """Load embedding model and open vector store."""
        self._embeddings.prepare()
        self._store.prepare()
        logger.info("RAGRetriever ready")

    @property
    def is_ready(self) -> bool:
        return self._embeddings.is_ready and self._store.is_ready

    # ------------------------------------------------------------------ #
    # Ingestion
    # ------------------------------------------------------------------ #

    def ingest_file(self, path: Path, replace: bool = False) -> int:
        """Chunk, embed and store a single document.

        Args:
            path: Path to text/md/pdf file.
            replace: If True, delete existing chunks for this source first.

        Returns:
            Number of chunks ingested.
        """
        if replace:
            self._store.delete_source(path.name)

        chunks = self._loader.load_file(path)
        if not chunks:
            return 0

        texts = [c.text for c in chunks]
        embeddings = self._embeddings.encode(texts)
        self._store.add_chunks(chunks, embeddings)
        return len(chunks)

    def ingest_directory(self, directory: Path, replace_all: bool = False) -> int:
        """Ingest all supported files in a directory.

        Args:
            directory: Path to knowledge base directory.
            replace_all: If True, reset the collection before ingesting.

        Returns:
            Total number of chunks ingested.
        """
        if replace_all:
            self._store.reset()

        chunks = self._loader.load_directory(directory)
        if not chunks:
            logger.warning(f"No documents found in {directory}")
            return 0

        texts = [c.text for c in chunks]
        embeddings = self._embeddings.encode(texts)
        self._store.add_chunks(chunks, embeddings)
        logger.info(f"Ingested {len(chunks)} chunks from {directory}")
        return len(chunks)

    # ------------------------------------------------------------------ #
    # Retrieval
    # ------------------------------------------------------------------ #

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        language: Optional[str] = None,
    ) -> List[dict]:
        """Retrieve the most relevant chunks for a query.

        Args:
            query: User question (Arabic or English).
            top_k: Override default top-k.
            language: Filter by language ('ar'/'en') or None for all.

        Returns:
            List of result dicts: {id, text, metadata, distance}.
        """
        k = top_k or self._top_k
        query_emb = self._embeddings.encode_query(query)
        results = self._store.query(query_emb, top_k=k, filter_language=language)
        logger.debug(f"Retrieved {len(results)} chunks for query: '{query[:60]}…'")
        return results

    # ------------------------------------------------------------------ #
    # Prompt building
    # ------------------------------------------------------------------ #

    def build_rag_prompt(
        self,
        query: str,
        system_prompt: str = "",
        language: Optional[str] = None,
    ) -> List[dict]:
        """Build an OpenAI-format message list with RAG context injected.

        Only chunks whose cosine distance is <= RAG_MAX_DISTANCE are
        injected. If nothing meets the threshold, the system prompt is
        used as-is — otherwise the LLM will latch onto whatever topic
        dominates the KB (e.g. Log Analysis) and pivot every unrelated
        answer toward it.
        """
        lang = language or detect_language(query)
        results = self.retrieve(query, language=None)  # search all languages

        threshold = getattr(settings, "RAG_MAX_DISTANCE", None)
        relevant = [
            r for r in results
            if threshold is None or r.get("distance", 0.0) <= threshold
        ]

        if threshold is not None and results and not relevant:
            top = results[0]
            logger.debug(
                f"RAG: dropping {len(results)} chunks — top distance "
                f"{top.get('distance', 0):.3f} > threshold {threshold} "
                f"(query: '{query[:60]}…')"
            )

        context_parts = [
            f"[{r['metadata'].get('source', 'unknown')}]\n{r['text']}"
            for r in relevant
        ]

        if context_parts:
            context_block = "\n\n---\n\n".join(context_parts)
            if lang == "ar":
                context_header = "المعلومات ذات الصلة من قاعدة المعرفة:\n\n"
            else:
                context_header = "Relevant information from knowledge base:\n\n"

            augmented_system = (
                f"{system_prompt}\n\n{context_header}{context_block}"
                if system_prompt
                else f"{context_header}{context_block}"
            )
        else:
            augmented_system = system_prompt

        messages: List[dict] = []
        if augmented_system:
            messages.append({"role": "system", "content": augmented_system})
        messages.append({"role": "user", "content": query})
        return messages

    @property
    def store_count(self) -> int:
        return self._store.count

    @property
    def embedding_service(self) -> EmbeddingService:
        return self._embeddings
