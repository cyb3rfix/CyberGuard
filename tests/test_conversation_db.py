"""Tests for ConversationDB — SQLite schema init and connection management."""

from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path

import pytest


def _make_db(tmp_path: Path):
    from core.storage.conversation_db import ConversationDB
    return ConversationDB(db_path=tmp_path / "test.db")


def test_db_import():
    from core.storage.conversation_db import ConversationDB
    assert ConversationDB is not None


def test_db_creates_file(tmp_path):
    db_path = tmp_path / "test.db"
    from core.storage.conversation_db import ConversationDB
    ConversationDB(db_path=db_path)
    assert db_path.exists()


def test_db_creates_conversations_table(tmp_path):
    db = _make_db(tmp_path)
    with db.connection() as conn:
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='conversations'"
        ).fetchone()
    assert row is not None


def test_db_creates_messages_table(tmp_path):
    db = _make_db(tmp_path)
    with db.connection() as conn:
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='messages'"
        ).fetchone()
    assert row is not None


def test_db_creates_attached_documents_table(tmp_path):
    db = _make_db(tmp_path)
    with db.connection() as conn:
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='attached_documents'"
        ).fetchone()
    assert row is not None


def test_db_connection_commits(tmp_path):
    db = _make_db(tmp_path)
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO conversations (user_face_id, title) VALUES (?, ?)",
            ("ali", "test"),
        )
    # Re-open and verify
    with db.connection() as conn:
        row = conn.execute("SELECT title FROM conversations WHERE user_face_id='ali'").fetchone()
    assert row is not None
    assert row[0] == "test"


def test_db_connection_rolls_back_on_error(tmp_path):
    db = _make_db(tmp_path)
    try:
        with db.connection() as conn:
            conn.execute(
                "INSERT INTO conversations (user_face_id, title) VALUES (?, ?)",
                ("ali", "will rollback"),
            )
            raise ValueError("forced error")
    except ValueError:
        pass
    with db.connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
    assert count == 0


def test_db_idempotent_init(tmp_path):
    """Calling ConversationDB twice on same path should not raise."""
    from core.storage.conversation_db import ConversationDB
    ConversationDB(db_path=tmp_path / "test.db")
    ConversationDB(db_path=tmp_path / "test.db")  # must not fail


def test_db_foreign_key_cascade(tmp_path):
    db = _make_db(tmp_path)
    with db.connection() as conn:
        cursor = conn.execute(
            "INSERT INTO conversations (user_face_id, title) VALUES ('u', 't')"
        )
        conv_id = cursor.lastrowid
        conn.execute(
            "INSERT INTO messages (conversation_id, role, content) VALUES (?, 'user', 'hi')",
            (conv_id,),
        )
    with db.connection() as conn:
        conn.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
    with db.connection() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM messages WHERE conversation_id = ?", (conv_id,)
        ).fetchone()[0]
    assert count == 0
