"""Embedding service using paraphrase-multilingual-MiniLM-L12-v2 via ONNX Runtime.

Runs fully on CPU without PyTorch — uses onnxruntime + transformers tokenizer.
Model file: onnx/model_qint8_arm64.onnx (quantized INT8, optimised for ARM64).
"""

from __future__ import annotations

from pathlib import Path
from typing import List

import numpy as np

from config import settings
from utils.logger import logger


class EmbeddingService:
    """Generates sentence embeddings for Arabic and English text.

    Uses paraphrase-multilingual-MiniLM-L12-v2 (384-dim) via ONNX Runtime.
    Model is loaded lazily on first use via prepare().
    """

    def __init__(
        self,
        model_name: str = settings.EMBEDDING_MODEL,
        cache_dir: Path = settings.EMBEDDING_CACHE_DIR,
    ) -> None:
        self._model_name = model_name
        self._cache_dir = cache_dir
        self._tokenizer = None
        self._session = None
        self._input_names: set = set()

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def prepare(self) -> None:
        """Load the embedding model (tokenizer + ONNX session)."""
        from transformers import AutoTokenizer
        import onnxruntime as ort

        # Locate model directory (same logic as before)
        local_candidates = [
            self._cache_dir / self._model_name,
            self._cache_dir / f"sentence-transformers_{self._model_name}",
        ]
        model_source: str = self._model_name
        for candidate in local_candidates:
            if (candidate / "config.json").exists():
                model_source = str(candidate)
                break

        onnx_path = Path(model_source) / "onnx" / "model_qint8_arm64.onnx"
        if not onnx_path.exists():
            raise FileNotFoundError(
                f"ONNX model not found at {onnx_path}. "
                "Run: wget -P data/models/embeddings/sentence-transformers_"
                "paraphrase-multilingual-MiniLM-L12-v2/onnx/ "
                "https://huggingface.co/sentence-transformers/"
                "paraphrase-multilingual-MiniLM-L12-v2/resolve/main/onnx/model_qint8_arm64.onnx"
            )

        logger.info(f"Loading tokenizer from '{model_source}'")
        self._tokenizer = AutoTokenizer.from_pretrained(model_source)

        logger.info(f"Loading ONNX model from '{onnx_path}'")
        sess_options = ort.SessionOptions()
        sess_options.inter_op_num_threads = 4
        sess_options.intra_op_num_threads = 4
        self._session = ort.InferenceSession(
            str(onnx_path),
            sess_options=sess_options,
            providers=["CPUExecutionProvider"],
        )
        self._input_names = {i.name for i in self._session.get_inputs()}
        logger.info(f"Embedding model ready (ONNX/ARM64) — dim={self.embedding_dim}")

    @property
    def is_ready(self) -> bool:
        return self._session is not None

    @property
    def embedding_dim(self) -> int:
        if self._session is None:
            return 384
        # last output shape is [batch, seq_len, dim]
        return self._session.get_outputs()[0].shape[2]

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
        if self._session is None:
            raise RuntimeError("EmbeddingService: call prepare() before encode()")

        all_embeddings: List[np.ndarray] = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]

            encoded = self._tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=128,
                return_tensors="np",
            )

            # Only pass inputs the model expects; add token_type_ids as zeros if missing
            inputs = {k: v for k, v in encoded.items() if k in self._input_names}
            if "token_type_ids" in self._input_names and "token_type_ids" not in inputs:
                inputs["token_type_ids"] = np.zeros_like(encoded["input_ids"])

            # Run ONNX inference → [batch, seq_len, 384]
            outputs = self._session.run(None, inputs)
            token_embeddings = outputs[0].astype(np.float32)

            # Mean pooling weighted by attention mask
            mask = encoded["attention_mask"][:, :, np.newaxis].astype(np.float32)
            sum_embeddings = (token_embeddings * mask).sum(axis=1)
            sum_mask = mask.sum(axis=1).clip(min=1e-9)
            embeddings = sum_embeddings / sum_mask

            # L2 normalise
            norms = np.linalg.norm(embeddings, axis=1, keepdims=True).clip(min=1e-9)
            all_embeddings.append((embeddings / norms).astype(np.float32))

        return np.concatenate(all_embeddings, axis=0)

    def encode_query(self, query: str) -> np.ndarray:
        """Encode a single query string.

        Args:
            query: Search query text.

        Returns:
            Float32 array of shape (embedding_dim,).
        """
        return self.encode([query])[0]
