"""Tests for face module — all hardware-independent (no model download needed)."""

from __future__ import annotations

import pickle
import numpy as np
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch


# ======================================================================
# FaceDatabase tests
# ======================================================================

@pytest.fixture
def tmp_db_path(tmp_path: Path) -> Path:
    return tmp_path / "faces" / "face_db.pkl"


@pytest.fixture
def face_db(tmp_db_path: Path):
    from core.face.face_database import FaceDatabase
    return FaceDatabase(db_path=tmp_db_path)


def test_face_database_import():
    from core.face.face_database import FaceDatabase
    assert FaceDatabase is not None


def test_face_database_starts_empty(face_db):
    assert len(face_db) == 0
    assert face_db.names == []


def test_face_database_add_and_get(face_db):
    emb = np.random.randn(512).astype(np.float32)
    emb /= np.linalg.norm(emb)
    face_db.add("Alice", emb, auto_save=False)

    assert "Alice" in face_db
    assert len(face_db) == 1
    stored = face_db.get("Alice")
    np.testing.assert_array_almost_equal(stored, emb)


def test_face_database_save_and_reload(tmp_db_path: Path):
    from core.face.face_database import FaceDatabase

    emb = np.random.randn(512).astype(np.float32)
    emb /= np.linalg.norm(emb)

    db1 = FaceDatabase(db_path=tmp_db_path)
    db1.add("Bob", emb)  # auto_save=True

    db2 = FaceDatabase(db_path=tmp_db_path)
    assert "Bob" in db2
    np.testing.assert_array_almost_equal(db2.get("Bob"), emb)


def test_face_database_remove(face_db):
    emb = np.ones(512, dtype=np.float32)
    face_db.add("Charlie", emb, auto_save=False)
    assert face_db.remove("Charlie", auto_save=False) is True
    assert "Charlie" not in face_db
    assert face_db.remove("Charlie", auto_save=False) is False


def test_face_database_all_returns_copy(face_db):
    emb = np.zeros(512, dtype=np.float32)
    face_db.add("Dave", emb, auto_save=False)
    snapshot = face_db.all()
    assert "Dave" in snapshot
    # Mutating snapshot must not affect the db
    del snapshot["Dave"]
    assert "Dave" in face_db


def test_face_database_handles_corrupt_pkl(tmp_db_path: Path):
    from core.face.face_database import FaceDatabase

    tmp_db_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_db_path.write_bytes(b"not valid pickle data")

    db = FaceDatabase(db_path=tmp_db_path)  # must not raise
    assert len(db) == 0


# ======================================================================
# FaceRecognizer tests
# ======================================================================

@pytest.fixture
def recognizer():
    from core.face.face_recognizer import FaceRecognizer
    return FaceRecognizer(threshold=0.5)


def _unit(v: np.ndarray) -> np.ndarray:
    return (v / np.linalg.norm(v)).astype(np.float32)


def test_face_recognizer_import():
    from core.face.face_recognizer import FaceRecognizer, cosine_similarity
    assert FaceRecognizer is not None
    assert cosine_similarity is not None


def test_cosine_similarity_identical():
    from core.face.face_recognizer import cosine_similarity
    v = _unit(np.random.randn(512).astype(np.float32))
    assert cosine_similarity(v, v) == pytest.approx(1.0, abs=1e-5)


def test_cosine_similarity_orthogonal():
    from core.face.face_recognizer import cosine_similarity
    a = np.zeros(512, dtype=np.float32)
    b = np.zeros(512, dtype=np.float32)
    a[0] = 1.0
    b[1] = 1.0
    assert cosine_similarity(a, b) == pytest.approx(0.0, abs=1e-5)


def test_recognizer_match_known_identity(recognizer):
    emb = _unit(np.random.randn(512).astype(np.float32))
    db = {"Alice": emb.copy()}
    name, sim = recognizer.match(emb, db)
    assert name == "Alice"
    assert sim > 0.99


def test_recognizer_no_match_below_threshold(recognizer):
    ref = _unit(np.ones(512, dtype=np.float32))
    probe = _unit(-np.ones(512, dtype=np.float32))  # opposite direction
    db = {"Alice": ref}
    name, sim = recognizer.match(probe, db)
    assert name is None
    assert sim < 0.5


def test_recognizer_empty_database(recognizer):
    probe = _unit(np.random.randn(512).astype(np.float32))
    name, sim = recognizer.match(probe, {})
    assert name is None
    assert sim == 0.0


def test_recognizer_picks_closest(recognizer):
    a = _unit(np.ones(512, dtype=np.float32))
    b = _unit(-np.ones(512, dtype=np.float32))
    probe = _unit(np.ones(512, dtype=np.float32) + np.random.randn(512).astype(np.float32) * 0.01)
    db = {"A": a, "B": b}
    name, _ = recognizer.match(probe, db)
    assert name == "A"


def test_recognizer_threshold_validation(recognizer):
    with pytest.raises(ValueError):
        recognizer.threshold = 1.5
    with pytest.raises(ValueError):
        recognizer.threshold = -0.1


def test_average_embeddings():
    from core.face.face_recognizer import FaceRecognizer
    embs = [_unit(np.random.randn(512).astype(np.float32)) for _ in range(5)]
    avg = FaceRecognizer.average_embeddings(embs)
    assert avg.shape == (512,)
    assert avg.dtype == np.float32
    assert pytest.approx(np.linalg.norm(avg), abs=1e-5) == 1.0


def test_average_embeddings_raises_on_empty():
    from core.face.face_recognizer import FaceRecognizer
    with pytest.raises(ValueError):
        FaceRecognizer.average_embeddings([])


# ======================================================================
# FaceDetector tests (mocked InsightFace — no download)
# ======================================================================

def test_face_detector_import():
    from core.face.face_detector import FaceDetector
    assert FaceDetector is not None


def test_face_detector_not_ready_before_prepare():
    from core.face.face_detector import FaceDetector
    det = FaceDetector()
    assert not det.is_ready


def test_face_detector_detect_without_prepare_returns_empty():
    from core.face.face_detector import FaceDetector
    det = FaceDetector()
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    result = det.detect(frame)
    assert result == []


def test_face_detector_detect_returns_faces(tmp_path):
    from core.face.face_detector import FaceDetector

    mock_face = MagicMock()
    mock_face.bbox = np.array([100, 100, 200, 200], dtype=np.float32)
    mock_face.embedding = _unit(np.random.randn(512).astype(np.float32))

    mock_app = MagicMock()
    mock_app.get.return_value = [mock_face]

    det = FaceDetector(model_root=str(tmp_path))

    with patch("insightface.app.FaceAnalysis", return_value=mock_app):
        det.prepare()

    det._app = mock_app
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    faces = det.detect(frame)
    assert len(faces) == 1


def test_face_detector_get_embeddings(tmp_path):
    from core.face.face_detector import FaceDetector

    raw_emb = _unit(np.random.randn(512).astype(np.float32))
    mock_face = MagicMock()
    mock_face.bbox = np.array([50, 50, 150, 150], dtype=np.float32)
    mock_face.embedding = raw_emb

    mock_app = MagicMock()
    mock_app.get.return_value = [mock_face]

    det = FaceDetector(model_root=str(tmp_path))
    det._app = mock_app

    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    embeddings = det.get_embeddings(frame)

    assert len(embeddings) == 1
    assert embeddings[0].shape == (512,)
    assert pytest.approx(np.linalg.norm(embeddings[0]), abs=1e-5) == 1.0


def test_face_detector_get_largest_face(tmp_path):
    from core.face.face_detector import FaceDetector

    small = MagicMock()
    small.bbox = np.array([0, 0, 50, 50], dtype=np.float32)
    large = MagicMock()
    large.bbox = np.array([0, 0, 200, 200], dtype=np.float32)

    mock_app = MagicMock()
    mock_app.get.return_value = [small, large]

    det = FaceDetector(model_root=str(tmp_path))
    det._app = mock_app

    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    result = det.get_largest_face(frame)
    assert result is large


def test_face_detector_get_largest_face_returns_none_on_empty(tmp_path):
    from core.face.face_detector import FaceDetector

    mock_app = MagicMock()
    mock_app.get.return_value = []

    det = FaceDetector(model_root=str(tmp_path))
    det._app = mock_app

    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    assert det.get_largest_face(frame) is None
