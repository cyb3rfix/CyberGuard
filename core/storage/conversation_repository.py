"""CRUD operations for conversations and messages."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from core.storage.conversation_db import ConversationDB
from utils.logger import logger


@dataclass
class ConversationRecord:
    """Represents one row from the conversations table."""

    id: int
    user_face_id: str
    title: str
    created_at: str
    updated_at: str
    language: str
    mode: str


@dataclass
class MessageRecord:
    """Represents one row from the messages table."""

    id: int
    conversation_id: int
    role: str
    content: str
    timestamp: str


class ConversationRepository:
    """High-level CRUD for conversations and messages."""

    def __init__(self, db: Optional[ConversationDB] = None) -> None:
        self._db = db or ConversationDB()

    # ------------------------------------------------------------------ #
    # Conversations
    # ------------------------------------------------------------------ #

    def create_conversation(
        self,
        user_face_id: str,
        title: str = "محادثة جديدة",
        language: str = "ar",
        mode: str = "online",
    ) -> int:
        """Insert a new conversation and return its auto-assigned ID.

        Args:
            user_face_id: Identifier for the logged-in user.
            title: Display title (updated automatically from first message).
            language: Default response language ('ar' | 'en').
            mode: LLM mode used ('online' | 'offline').

        Returns:
            The new conversation's primary key.
        """
        with self._db.connection() as conn:
            cursor = conn.execute(
                "INSERT INTO conversations (user_face_id, title, language, mode) "
                "VALUES (?, ?, ?, ?)",
                (user_face_id, title, language, mode),
            )
            conv_id: int = cursor.lastrowid
        logger.debug(f"ConversationRepository: created conversation id={conv_id}")
        return conv_id

    def get_conversation(self, conversation_id: int) -> Optional[ConversationRecord]:
        """Fetch a conversation by primary key, or None if not found."""
        with self._db.connection() as conn:
            row = conn.execute(
                "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
            ).fetchone()
        if row is None:
            return None
        return ConversationRecord(**dict(row))

    def list_conversations(self, user_face_id: str) -> List[ConversationRecord]:
        """Return all conversations for a user, newest-first by updated_at."""
        with self._db.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM conversations WHERE user_face_id = ? "
                "ORDER BY updated_at DESC, id DESC",
                (user_face_id,),
            ).fetchall()
        return [ConversationRecord(**dict(r)) for r in rows]

    def update_title(self, conversation_id: int, title: str) -> None:
        """Update the display title of a conversation."""
        with self._db.connection() as conn:
            conn.execute(
                "UPDATE conversations SET title = ?, updated_at = CURRENT_TIMESTAMP "
                "WHERE id = ?",
                (title, conversation_id),
            )

    def touch(self, conversation_id: int) -> None:
        """Bump updated_at to now (used when a new message is added)."""
        with self._db.connection() as conn:
            conn.execute(
                "UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (conversation_id,),
            )

    def delete_conversation(self, conversation_id: int) -> None:
        """Delete a conversation; CASCADE removes its messages automatically."""
        with self._db.connection() as conn:
            conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        logger.debug(f"ConversationRepository: deleted conversation id={conversation_id}")

    # ------------------------------------------------------------------ #
    # Messages
    # ------------------------------------------------------------------ #

    def add_message(self, conversation_id: int, role: str, content: str) -> int:
        """Append a message to a conversation and update the conversation's timestamp.

        Args:
            conversation_id: Parent conversation.
            role: 'user' or 'assistant'.
            content: Full message text.

        Returns:
            The new message's primary key.
        """
        with self._db.connection() as conn:
            cursor = conn.execute(
                "INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)",
                (conversation_id, role, content),
            )
            conn.execute(
                "UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (conversation_id,),
            )
            msg_id: int = cursor.lastrowid
        return msg_id

    def get_messages(self, conversation_id: int) -> List[MessageRecord]:
        """Return all messages for a conversation in insertion order."""
        with self._db.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY id",
                (conversation_id,),
            ).fetchall()
        return [MessageRecord(**dict(r)) for r in rows]
