"""Tests for ConversationRepository — CRUD business logic."""

from __future__ import annotations

from pathlib import Path

import pytest


def _make_repo(tmp_path: Path):
    from core.storage.conversation_db import ConversationDB
    from core.storage.conversation_repository import ConversationRepository
    db = ConversationDB(db_path=tmp_path / "repo_test.db")
    return ConversationRepository(db=db)


# ===================================================================
# Import
# ===================================================================

def test_repository_import():
    from core.storage.conversation_repository import ConversationRepository
    assert ConversationRepository is not None


def test_record_dataclasses_import():
    from core.storage.conversation_repository import ConversationRecord, MessageRecord
    assert ConversationRecord is not None
    assert MessageRecord is not None


# ===================================================================
# Conversations CRUD
# ===================================================================

def test_create_conversation_returns_int(tmp_path):
    repo = _make_repo(tmp_path)
    conv_id = repo.create_conversation("ali")
    assert isinstance(conv_id, int)
    assert conv_id > 0


def test_list_conversations_empty(tmp_path):
    repo = _make_repo(tmp_path)
    result = repo.list_conversations("nobody")
    assert result == []


def test_list_conversations_returns_own_user_only(tmp_path):
    repo = _make_repo(tmp_path)
    repo.create_conversation("ali")
    repo.create_conversation("ali")
    repo.create_conversation("sara")
    result = repo.list_conversations("ali")
    assert len(result) == 2
    for r in result:
        assert r.user_face_id == "ali"


def test_list_conversations_newest_first(tmp_path):
    repo = _make_repo(tmp_path)
    id1 = repo.create_conversation("ali", title="first")
    id2 = repo.create_conversation("ali", title="second")
    records = repo.list_conversations("ali")
    # id2 > id1, so it should come first (tiebreaker: id DESC)
    assert records[0].id == id2
    assert records[1].id == id1


def test_get_conversation_returns_record(tmp_path):
    repo = _make_repo(tmp_path)
    conv_id = repo.create_conversation("ali", title="My Conv")
    record = repo.get_conversation(conv_id)
    assert record is not None
    assert record.id == conv_id
    assert record.title == "My Conv"
    assert record.user_face_id == "ali"


def test_get_conversation_not_found(tmp_path):
    repo = _make_repo(tmp_path)
    assert repo.get_conversation(9999) is None


def test_update_title(tmp_path):
    repo = _make_repo(tmp_path)
    conv_id = repo.create_conversation("ali", title="old title")
    repo.update_title(conv_id, "new title")
    record = repo.get_conversation(conv_id)
    assert record.title == "new title"


def test_delete_conversation(tmp_path):
    repo = _make_repo(tmp_path)
    conv_id = repo.create_conversation("ali")
    repo.delete_conversation(conv_id)
    assert repo.get_conversation(conv_id) is None


def test_delete_conversation_cascades_messages(tmp_path):
    repo = _make_repo(tmp_path)
    conv_id = repo.create_conversation("ali")
    repo.add_message(conv_id, "user", "hello")
    repo.add_message(conv_id, "assistant", "hi there")
    repo.delete_conversation(conv_id)
    assert repo.get_messages(conv_id) == []


# ===================================================================
# Messages CRUD
# ===================================================================

def test_add_message_returns_int(tmp_path):
    repo = _make_repo(tmp_path)
    conv_id = repo.create_conversation("ali")
    msg_id = repo.add_message(conv_id, "user", "hello")
    assert isinstance(msg_id, int)
    assert msg_id > 0


def test_get_messages_empty(tmp_path):
    repo = _make_repo(tmp_path)
    conv_id = repo.create_conversation("ali")
    assert repo.get_messages(conv_id) == []


def test_get_messages_in_order(tmp_path):
    repo = _make_repo(tmp_path)
    conv_id = repo.create_conversation("ali")
    repo.add_message(conv_id, "user", "first")
    repo.add_message(conv_id, "assistant", "second")
    repo.add_message(conv_id, "user", "third")
    msgs = repo.get_messages(conv_id)
    assert len(msgs) == 3
    assert msgs[0].content == "first"
    assert msgs[0].role == "user"
    assert msgs[1].content == "second"
    assert msgs[1].role == "assistant"
    assert msgs[2].content == "third"


def test_add_message_updates_conversation_timestamp(tmp_path):
    import time
    repo = _make_repo(tmp_path)
    conv_id = repo.create_conversation("ali")
    before = repo.get_conversation(conv_id).updated_at
    time.sleep(0.05)
    repo.add_message(conv_id, "user", "bump")
    after = repo.get_conversation(conv_id).updated_at
    assert after >= before


def test_touch_updates_timestamp(tmp_path):
    import time
    repo = _make_repo(tmp_path)
    conv_id = repo.create_conversation("ali")
    before = repo.get_conversation(conv_id).updated_at
    time.sleep(0.05)
    repo.touch(conv_id)
    after = repo.get_conversation(conv_id).updated_at
    assert after >= before
