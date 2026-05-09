"""Embedding service using paraphrase-multilingual-MiniLM-L12-v2."""

from __future__ import annotations

from pathlib import Path
from typing import List

import numpy as np

from config import settings
from utils.logger import logger


class EmbeddingService:
    """Generates sentence embeddings for Arabic and English text.

    Uses paraphrase-multilingual-MiniLM-L12-v2 (384-dim, ~118 MB).
    Model is loaded lazily on first use via prepare().
    """

    def __init__(
        self,
        model_name: str = settings.EMBEDDING_MODEL,
        cache_dir: Path = settings.EMBEDDING_CACHE_DIR,
    ) -> None:
        self._model_name = model_name
        self._cache_dir = cache_dir
        self._model = None

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def prepare(self) -> None:
        """Load (and optionally download) the embedding model."""
        from sentence_transformers import SentenceTransformer

        # Prefer a fully-downloaded local directory over HF Hub re-download.
        # Checked names: plain name, and "org_model" form used by our download script.
        local_candidates = [
            self._cache_dir / self._model_name,
            self._cache_dir / f"sentence-transformers_{self._model_name}",
        ]
        model_source: str = self._model_name
        for candidate in local_candidates:
            if (candidate / "config.json").exists() and (
                (candidate / "pytorch_model.bin").exists()
                or (candidate / "model.safetensors").exists()
            ):
                model_source = str(candidate)
                break

        logger.info(f"Loading embedding model from '{model_source}'")
        self._model = SentenceTransformer(
            model_source,
            cache_folder=str(self._cache_dir) if model_source == self._model_name else None,
        )
        logger.info(f"Embedding model ready — dim={self.embedding_dim}")

    @property
    def is_ready(self) -> bool:
        return self._model is not None

    @property
    def embedding_dim(self) -> int:
        if self._model is None:
            return 384  # known dimension for this model
        try:
            return self._model.get_embedding_dimension()
        except AttributeError:
            return self._model.get_sentence_embedding_dimension()

    # ------------------------------------------------------------------ #
    # Encoding
    # ------------------------------------------------------------------ #

    def encode(self, texts: List[str], batch_size: int = 32) -> np.ndarray:
        """Encode a list of texts into L2-normalised embeddings.

        Args:
            texts: List of strings (Arabic, English, or mixed).
            batch_size: Number of texts to encode per batch.

        Returns:
            Float32 array of shape (len(texts), embedding_dim).

        Raises:
            RuntimeError: If prepare() has not been called.
        """
        if self._model is None:
            raise RuntimeError("EmbeddingService: call prepare() before encode()")

        vectors = self._model.encode(
            texts,
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vectors.astype(np.float32)

    def encode_query(self, query: str) -> np.ndarray:
        """Encode a single query string.

        Args:
            query: Search query text.

        Returns:
            Float32 array of shape (embedding_dim,).
        """
        vectors = self.encode([query])
        return vectors[0]
