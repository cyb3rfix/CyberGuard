"""ChromaDB-backed vector store for the RAG knowledge base."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import numpy as np

from config import settings
from core.rag.document_loader import Chunk
from utils.logger import logger

COLLECTION_NAME = "cyberguard_kb"


class VectorStore:
    """Persistent ChromaDB collection with cosine-similarity search.

    Embeddings are pre-computed externally (by EmbeddingService) and
    passed in — VectorStore only handles storage and retrieval.
    """

    def __init__(
        self,
        db_path: Path = settings.VECTOR_DB_PATH,
        collection_name: str = COLLECTION_NAME,
    ) -> None:
        self._db_path = db_path
        self._collection_name = collection_name
        self._client = None
        self._collection = None

    # ------------------------------------------------------------------ #
    # Factory helpers
    # ------------------------------------------------------------------ #

    @classmethod
    def for_conversation(cls, conversation_id: int) -> "VectorStore":
        """Return a VectorStore scoped to a single conversation."""
        return cls(collection_name=f"conv_{conversation_id}")

    @classmethod
    def delete_conversation_collection(cls, conversation_id: int) -> None:
        """Drop the ChromaDB collection for a conversation (best-effort)."""
        import chromadb
        from chromadb.config import Settings as ChromaSettings

        name = f"conv_{conversation_id}"
        db_path = settings.VECTOR_DB_PATH
        db_path.mkdir(parents=True, exist_ok=True)
        try:
            client = chromadb.PersistentClient(
                path=str(db_path),
                settings=ChromaSettings(anonymized_telemetry=False),
            )
            client.delete_collection(name)
            logger.info(f"VectorStore: deleted collection '{name}'")
        except Exception as exc:
            logger.warning(f"VectorStore: could not delete collection '{name}': {exc}")

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def prepare(self) -> None:
        """Open (or create) the persistent ChromaDB collection."""
        import chromadb
        from chromadb.config import Settings as ChromaSettings

        self._db_path.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=str(self._db_path),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(
            f"VectorStore ready — collection='{self._collection_name}', "
            f"docs={self._collection.count()}, path={self._db_path}"
        )

    @property
    def is_ready(self) -> bool:
        return self._collection is not None

    @property
    def count(self) -> int:
        if self._collection is None:
            return 0
        return self._collection.count()

    # ------------------------------------------------------------------ #
    # Write
    # ------------------------------------------------------------------ #

    def add_chunks(
        self,
        chunks: List[Chunk],
        embeddings: np.ndarray,
    ) -> None:
        """Insert chunks with their pre-computed embeddings.

        Silently skips chunks whose IDs already exist (upsert semantics
        would require deleting first — we prefer idempotent adds).

        Args:
            chunks: List of Chunk objects.
            embeddings: Float32 array of shape (len(chunks), dim).
        """
        if self._collection is None:
            raise RuntimeError("VectorStore: call prepare() before add_chunks()")

        if len(chunks) != len(embeddings):
            raise ValueError(
                f"chunks ({len(chunks)}) and embeddings ({len(embeddings)}) length mismatch"
            )

        ids = [c.doc_id for c in chunks]
        texts = [c.text for c in chunks]
        metadatas = [c.to_metadata() for c in chunks]
        vecs = embeddings.tolist()

        # Upsert in batches of 500 to avoid ChromaDB size limits
        batch = 500
        for i in range(0, len(ids), batch):
            self._collection.upsert(
                ids=ids[i:i+batch],
                documents=texts[i:i+batch],
                embeddings=vecs[i:i+batch],
                metadatas=metadatas[i:i+batch],
            )

        logger.info(f"VectorStore: upserted {len(chunks)} chunks")

    def delete_source(self, source: str) -> None:
        """Delete all chunks from a specific source file.

        Args:
            source: File basename (e.g. 'sample_ar.txt').
        """
        if self._collection is None:
            raise RuntimeError("VectorStore: call prepare() before delete_source()")

        self._collection.delete(where={"source": source})
        logger.info(f"VectorStore: deleted all chunks for source='{source}'")

    def reset(self) -> None:
        """Drop and recreate the collection (clears all data)."""
        if self._client is None:
            raise RuntimeError("VectorStore: call prepare() before reset()")

        self._client.delete_collection(self._collection_name)
        self._collection = self._client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("VectorStore: collection reset")

    # ------------------------------------------------------------------ #
    # Query
    # ------------------------------------------------------------------ #

    def query(
        self,
        query_embedding: np.ndarray,
        top_k: int = settings.TOP_K,
        filter_language: Optional[str] = None,
    ) -> List[dict]:
        """Retrieve the top-k most similar chunks.

        Args:
            query_embedding: Float32 array (dim,).
            top_k: Number of results to return.
            filter_language: Optional 'ar' or 'en' to restrict results.

        Returns:
            List of dicts with keys: id, text, metadata, distance.
            Sorted by ascending distance (most similar first).
        """
        if self._collection is None:
            raise RuntimeError("VectorStore: call prepare() before query()")

        if self._collection.count() == 0:
            return []

        where = {"language": filter_language} if filter_language else None

        results = self._collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=min(top_k, self._collection.count()),
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        output = []
        ids = results["ids"][0]
        docs = results["documents"][0]
        metas = results["metadatas"][0]
        dists = results["distances"][0]

        for doc_id, text, meta, dist in zip(ids, docs, metas, dists):
            output.append({
                "id": doc_id,
                "text": text,
                "metadata": meta,
                "distance": dist,
            })

        return output
