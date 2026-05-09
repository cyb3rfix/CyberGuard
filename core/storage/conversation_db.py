"""SQLite database manager for conversation persistence."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional

from config import settings
from utils.logger import logger


class ConversationDB:
    """Manages the SQLite connection and schema for conversations.

    Thread safety: opens a new connection per operation, safe for use
    from both the Qt main thread and QThread workers.
    """

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._path = db_path or settings.CONVERSATIONS_DB_PATH
        self._init_schema()

    @contextmanager
    def connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Yield a SQLite connection, commit on success, rollback on error."""
        conn = sqlite3.connect(
            str(self._path),
            check_same_thread=False,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        """Create tables and indexes if they don't exist yet."""
        with self.connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_face_id TEXT NOT NULL,
                    title       TEXT NOT NULL DEFAULT 'محادثة جديدة',
                    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    language    TEXT DEFAULT 'ar',
                    mode        TEXT DEFAULT 'online'
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER NOT NULL,
                    role            TEXT NOT NULL,
                    content         TEXT NOT NULL,
                    timestamp       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (conversation_id)
                        REFERENCES conversations(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS attached_documents (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER NOT NULL,
                    filename        TEXT NOT NULL,
                    file_path       TEXT,
                    chunks_count    INTEGER,
                    ingested_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (conversation_id)
                        REFERENCES conversations(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_messages_conversation
                    ON messages(conversation_id);

                CREATE INDEX IF NOT EXISTS idx_conversations_user
                    ON conversations(user_face_id);
            """)
        logger.debug(f"ConversationDB ready at {self._path}")
