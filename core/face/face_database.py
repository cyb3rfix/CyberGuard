"""Persistent face database — stores mean embeddings keyed by name."""

from __future__ import annotations

import pickle
import threading
from pathlib import Path
from typing import Optional

import numpy as np

from config import settings
from utils.logger import logger


class FaceDatabase:
    """Thread-safe in-memory store with pickle persistence.

    Layout on disk (face_db.pkl):
        {name: np.ndarray(512,)}  — mean L2-normalised embedding per person
    """

    def __init__(self, db_path: Path = settings.FACE_DB_PATH) -> None:
        self._path = db_path
        self._lock = threading.Lock()
        self._db: dict[str, np.ndarray] = {}
        self._load()

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #

    def _load(self) -> None:
        if self._path.exists():
            try:
                with open(self._path, "rb") as f:
                    data = pickle.load(f)
                if isinstance(data, dict):
                    self._db = data
                    logger.info(f"FaceDatabase loaded — {len(self._db)} identities from {self._path}")
                else:
                    logger.warning("face_db.pkl has unexpected format — starting fresh")
            except Exception as exc:
                logger.warning(f"Failed to load face_db.pkl: {exc} — starting fresh")
        else:
            logger.info("No face_db.pkl found — starting with empty database")

    def save(self) -> None:
        """Persist the current database to disk."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with open(self._path, "wb") as f:
                pickle.dump(self._db, f)
        logger.info(f"FaceDatabase saved — {len(self._db)} identities to {self._path}")

    # ------------------------------------------------------------------ #
    # CRUD
    # ------------------------------------------------------------------ #

    def add(self, name: str, embedding: np.ndarray, auto_save: bool = True) -> None:
        """Register or replace an identity.

        Args:
            name: Person's name (case-sensitive).
            embedding: L2-normalised float32 array (512,).
            auto_save: Persist to disk immediately after adding.
        """
        with self._lock:
            self._db[name] = embedding.astype(np.float32)
        logger.info(f"FaceDatabase: added/updated '{name}'")
        if auto_save:
            self.save()

    def remove(self, name: str, auto_save: bool = True) -> bool:
        """Delete an identity.

        Returns:
            True if the name existed and was removed, False otherwise.
        """
        with self._lock:
            existed = name in self._db
            if existed:
                del self._db[name]

        if existed:
            logger.info(f"FaceDatabase: removed '{name}'")
            if auto_save:
                self.save()
        return existed

    def get(self, name: str) -> Optional[np.ndarray]:
        """Return the stored embedding for name, or None."""
        with self._lock:
            return self._db.get(name)

    def all(self) -> dict[str, np.ndarray]:
        """Return a shallow copy of the entire database."""
        with self._lock:
            return dict(self._db)

    def __len__(self) -> int:
        with self._lock:
            return len(self._db)

    def __contains__(self, name: str) -> bool:
        with self._lock:
            return name in self._db

    @property
    def names(self) -> list[str]:
        with self._lock:
            return list(self._db.keys())
