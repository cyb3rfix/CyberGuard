"""Face recognition — compares embeddings via cosine similarity."""

from __future__ import annotations

from typing import Optional, Tuple

import numpy as np

from config import settings
from utils.logger import logger


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Compute cosine similarity between two normalised vectors.

    Args:
        a: float32 array, already L2-normalised.
        b: float32 array, already L2-normalised.

    Returns:
        Similarity in [-1, 1]. Higher = more similar.
    """
    return float(np.dot(a, b))


class FaceRecognizer:
    """Matches a probe embedding against a database of known embeddings.

    Threshold is configurable; defaults to settings.FACE_MATCH_THRESHOLD (0.5).
    """

    def __init__(self, threshold: float = settings.FACE_MATCH_THRESHOLD) -> None:
        self._threshold = threshold

    @property
    def threshold(self) -> float:
        return self._threshold

    @threshold.setter
    def threshold(self, value: float) -> None:
        if not 0.0 <= value <= 1.0:
            raise ValueError(f"Threshold must be in [0, 1], got {value}")
        self._threshold = value

    # ------------------------------------------------------------------ #
    # Matching
    # ------------------------------------------------------------------ #

    def match(
        self,
        probe: np.ndarray,
        database: dict[str, np.ndarray],
    ) -> Tuple[Optional[str], float]:
        """Find the closest identity in the database.

        Args:
            probe: L2-normalised float32 embedding (512,).
            database: Mapping of name → mean embedding.

        Returns:
            (name, similarity) of best match if similarity >= threshold,
            otherwise (None, similarity).
        """
        if not database:
            return None, 0.0

        best_name: Optional[str] = None
        best_sim: float = -1.0

        for name, ref_emb in database.items():
            sim = cosine_similarity(probe, ref_emb)
            if sim > best_sim:
                best_sim = sim
                best_name = name

        if best_sim >= self._threshold:
            logger.debug(f"Face matched: '{best_name}' (sim={best_sim:.3f})")
            return best_name, best_sim

        logger.debug(f"No match — best sim={best_sim:.3f} < threshold={self._threshold}")
        return None, best_sim

    # ------------------------------------------------------------------ #
    # Embedding aggregation (used during registration)
    # ------------------------------------------------------------------ #

    @staticmethod
    def average_embeddings(embeddings: list[np.ndarray]) -> np.ndarray:
        """Compute mean of a list of embeddings and re-normalise.

        Args:
            embeddings: List of float32 arrays shape (512,).

        Returns:
            Mean L2-normalised embedding.

        Raises:
            ValueError: If embeddings list is empty.
        """
        if not embeddings:
            raise ValueError("Cannot average empty embedding list")

        stacked = np.stack(embeddings, axis=0)
        mean = stacked.mean(axis=0)
        norm = np.linalg.norm(mean)
        if norm > 0:
            mean = mean / norm
        return mean.astype(np.float32)
