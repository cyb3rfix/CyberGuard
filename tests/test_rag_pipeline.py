"""Tests for RAG pipeline — unit tests (mocked) + integration test (real files)."""

from __future__ import annotations

import numpy as np
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch


# ======================================================================
# DocumentLoader
# ======================================================================

def test_document_loader_import():
    from core.rag.document_loader import DocumentLoader, Chunk
    assert DocumentLoader is not None
    assert Chunk is not None


def test_chunk_doc_id():
    from core.rag.document_loader import Chunk
    c = Chunk(text="hello", source="test.txt", chunk_index=3,
              language="en", char_start=0, char_end=5)
    assert c.doc_id == "test.txt_3"


def test_document_loader_splits_text(tmp_path):
    from core.rag.document_loader import DocumentLoader

    text = "A" * 600
    f = tmp_path / "test.txt"
    f.write_text(text)

    loader = DocumentLoader(chunk_size=500, overlap=50)
    chunks = loader.load_file(f)

    assert len(chunks) >= 2
    assert all(len(c.text) <= 500 for c in chunks)


def test_document_loader_overlap(tmp_path):
    from core.rag.document_loader import DocumentLoader

    text = "X" * 600
    f = tmp_path / "test.txt"
    f.write_text(text)

    loader = DocumentLoader(chunk_size=500, overlap=50)
    chunks = loader.load_file(f)

    # Second chunk should start 50 chars before end of first chunk
    assert chunks[1].char_start == chunks[0].char_end - 50


def test_document_loader_metadata(tmp_path):
    from core.rag.document_loader import DocumentLoader

    f = tmp_path / "sample.txt"
    f.write_text("Hello world. " * 50)

    loader = DocumentLoader()
    chunks = loader.load_file(f)

    assert chunks[0].source == "sample.txt"
    assert chunks[0].chunk_index == 0
    assert chunks[0].language in ("en", "ar")


def test_document_loader_empty_file(tmp_path):
    from core.rag.document_loader import DocumentLoader

    f = tmp_path / "empty.txt"
    f.write_text("")
    loader = DocumentLoader()
    chunks = loader.load_file(f)
    assert chunks == []


def test_document_loader_directory(tmp_path):
    from core.rag.document_loader import DocumentLoader

    (tmp_path / "a.txt").write_text("Hello world. " * 20)
    (tmp_path / "b.txt").write_text("مرحبا بالعالم. " * 20)
    (tmp_path / "ignore.csv").write_text("col1,col2")  # unsupported

    loader = DocumentLoader()
    chunks = loader.load_directory(tmp_path)

    sources = {c.source for c in chunks}
    assert "a.txt" in sources
    assert "b.txt" in sources
    assert "ignore.csv" not in sources


def test_document_loader_arabic_language_detected(tmp_path):
    from core.rag.document_loader import DocumentLoader

    f = tmp_path / "ar.txt"
    f.write_text("مرحبا بالعالم هذا نص عربي طويل جداً. " * 10)
    loader = DocumentLoader()
    chunks = loader.load_file(f)
    assert chunks[0].language == "ar"


# ======================================================================
# EmbeddingService (mocked)
# ======================================================================

def test_embedding_service_import():
    from core.rag.embeddings import EmbeddingService
    assert EmbeddingService is not None


def test_embedding_service_not_ready_before_prepare():
    from core.rag.embeddings import EmbeddingService
    svc = EmbeddingService()
    assert not svc.is_ready


def test_embedding_service_encode_raises_if_not_prepared():
    from core.rag.embeddings import EmbeddingService
    svc = EmbeddingService()
    with pytest.raises(RuntimeError, match="prepare"):
        svc.encode(["hello"])


def _ort_input(input_name: str):
    """Return a mock ONNX input descriptor with a real .name string attribute."""
    m = MagicMock()
    m.name = input_name
    return m


def _make_embedding_mocks(tmp_path, batch_size: int = 1):
    """Create a minimal mock setup for EmbeddingService (ONNX backend)."""
    # Fake model dir with config.json so prepare() finds it
    model_dir = tmp_path / "sentence-transformers_paraphrase-multilingual-MiniLM-L12-v2"
    onnx_dir = model_dir / "onnx"
    onnx_dir.mkdir(parents=True)
    (model_dir / "config.json").write_text("{}")
    (onnx_dir / "model_qint8_arm64.onnx").write_bytes(b"fake")

    # Mock tokenizer — returns numpy arrays when called
    mock_tokenizer = MagicMock()
    mock_tokenizer.return_value = {
        "input_ids": np.ones((batch_size, 8), dtype=np.int64),
        "attention_mask": np.ones((batch_size, 8), dtype=np.int64),
        "token_type_ids": np.zeros((batch_size, 8), dtype=np.int64),
    }

    # Mock ONNX session — output shape [batch, seq_len, 384]
    out_meta = MagicMock()
    out_meta.shape = [None, 8, 384]
    mock_session = MagicMock()
    mock_session.get_inputs.return_value = [
        _ort_input("input_ids"),
        _ort_input("attention_mask"),
        _ort_input("token_type_ids"),
    ]
    mock_session.get_outputs.return_value = [out_meta]
    mock_session.run.return_value = [np.random.randn(batch_size, 8, 384).astype(np.float32)]

    mock_ort = MagicMock()
    mock_ort.SessionOptions.return_value = MagicMock()
    mock_ort.InferenceSession.return_value = mock_session

    mock_transformers = MagicMock()
    mock_transformers.AutoTokenizer.from_pretrained.return_value = mock_tokenizer

    return model_dir, mock_ort, mock_transformers


def test_embedding_service_prepare_and_encode(tmp_path):
    from core.rag.embeddings import EmbeddingService

    _, mock_ort, mock_transformers = _make_embedding_mocks(tmp_path, batch_size=3)

    with patch.dict("sys.modules", {"onnxruntime": mock_ort, "transformers": mock_transformers}):
        svc = EmbeddingService(cache_dir=tmp_path)
        svc.prepare()
        result = svc.encode(["a", "b", "c"])

    assert result.shape == (3, 384)
    assert result.dtype == np.float32


def test_embedding_service_encode_query(tmp_path):
    from core.rag.embeddings import EmbeddingService

    _, mock_ort, mock_transformers = _make_embedding_mocks(tmp_path, batch_size=1)

    with patch.dict("sys.modules", {"onnxruntime": mock_ort, "transformers": mock_transformers}):
        svc = EmbeddingService(cache_dir=tmp_path)
        svc.prepare()
        result = svc.encode_query("hello")

    assert result.shape == (384,)


# ======================================================================
# VectorStore (mocked ChromaDB)
# ======================================================================

def test_vector_store_import():
    from core.rag.vector_store import VectorStore
    assert VectorStore is not None


def test_vector_store_not_ready_before_prepare():
    from core.rag.vector_store import VectorStore
    store = VectorStore()
    assert not store.is_ready


def _make_mock_collection(count: int = 0):
    col = MagicMock()
    col.count.return_value = count
    return col


def test_vector_store_prepare(tmp_path):
    from core.rag.vector_store import VectorStore

    mock_col = _make_mock_collection(0)
    mock_client = MagicMock()
    mock_client.get_or_create_collection.return_value = mock_col

    with patch("chromadb.PersistentClient", return_value=mock_client):
        store = VectorStore(db_path=tmp_path / "db")
        store.prepare()

    assert store.is_ready


def test_vector_store_add_and_query(tmp_path):
    from core.rag.vector_store import VectorStore
    from core.rag.document_loader import Chunk

    mock_col = _make_mock_collection(count=2)
    mock_col.query.return_value = {
        "ids": [["src.txt_0", "src.txt_1"]],
        "documents": [["chunk 0 text", "chunk 1 text"]],
        "metadatas": [[{"source": "src.txt", "chunk_index": 0, "language": "en",
                        "char_start": 0, "char_end": 100},
                       {"source": "src.txt", "chunk_index": 1, "language": "en",
                        "char_start": 50, "char_end": 150}]],
        "distances": [[0.1, 0.3]],
    }
    mock_client = MagicMock()
    mock_client.get_or_create_collection.return_value = mock_col

    chunks = [
        Chunk("chunk 0 text", "src.txt", 0, "en", 0, 100),
        Chunk("chunk 1 text", "src.txt", 1, "en", 50, 150),
    ]
    embeddings = np.random.randn(2, 384).astype(np.float32)

    with patch("chromadb.PersistentClient", return_value=mock_client):
        store = VectorStore(db_path=tmp_path / "db")
        store.prepare()
        store.add_chunks(chunks, embeddings)

        query_emb = np.random.randn(384).astype(np.float32)
        results = store.query(query_emb, top_k=2)

    assert len(results) == 2
    assert results[0]["distance"] == 0.1
    assert results[0]["text"] == "chunk 0 text"


def test_vector_store_add_length_mismatch(tmp_path):
    from core.rag.vector_store import VectorStore
    from core.rag.document_loader import Chunk

    mock_col = _make_mock_collection()
    mock_client = MagicMock()
    mock_client.get_or_create_collection.return_value = mock_col

    with patch("chromadb.PersistentClient", return_value=mock_client):
        store = VectorStore(db_path=tmp_path / "db")
        store.prepare()

    chunks = [Chunk("text", "f.txt", 0, "en", 0, 4)]
    embeddings = np.random.randn(3, 384).astype(np.float32)  # wrong size

    with pytest.raises(ValueError, match="length mismatch"):
        store.add_chunks(chunks, embeddings)


# ======================================================================
# RAGRetriever (mocked)
# ======================================================================

def test_rag_retriever_import():
    from core.rag.retriever import RAGRetriever
    assert RAGRetriever is not None


def test_rag_retriever_build_rag_prompt_english():
    from core.rag.retriever import RAGRetriever

    mock_emb = MagicMock()
    mock_emb.is_ready = True
    mock_emb.encode_query.return_value = np.zeros(384, dtype=np.float32)

    mock_store = MagicMock()
    mock_store.is_ready = True
    mock_store.query.return_value = [
        {"id": "en.txt_0", "text": "CyberGuard is an AI assistant.",
         "metadata": {"source": "en.txt"}, "distance": 0.1},
    ]

    retriever = RAGRetriever(embedding_service=mock_emb, vector_store=mock_store)
    messages = retriever.build_rag_prompt("What is CyberGuard?", "You are helpful.")

    assert any(m["role"] == "system" for m in messages)
    assert any(m["role"] == "user" for m in messages)
    system_content = next(m["content"] for m in messages if m["role"] == "system")
    assert "CyberGuard is an AI assistant" in system_content


def test_rag_retriever_build_rag_prompt_arabic():
    from core.rag.retriever import RAGRetriever

    mock_emb = MagicMock()
    mock_emb.is_ready = True
    mock_emb.encode_query.return_value = np.zeros(384, dtype=np.float32)

    mock_store = MagicMock()
    mock_store.is_ready = True
    mock_store.query.return_value = [
        {"id": "ar.txt_0", "text": "CyberGuard مساعد ذكي.",
         "metadata": {"source": "ar.txt"}, "distance": 0.05},
    ]

    retriever = RAGRetriever(embedding_service=mock_emb, vector_store=mock_store)
    messages = retriever.build_rag_prompt("ما هو CyberGuard؟")

    system_content = next(m["content"] for m in messages if m["role"] == "system")
    assert "المعلومات ذات الصلة" in system_content


def test_rag_retriever_empty_results_no_context():
    from core.rag.retriever import RAGRetriever

    mock_emb = MagicMock()
    mock_emb.is_ready = True
    mock_emb.encode_query.return_value = np.zeros(384, dtype=np.float32)

    mock_store = MagicMock()
    mock_store.is_ready = True
    mock_store.query.return_value = []

    retriever = RAGRetriever(embedding_service=mock_emb, vector_store=mock_store)
    messages = retriever.build_rag_prompt("hello", "Base system prompt.")

    system_content = next((m["content"] for m in messages if m["role"] == "system"), "")
    assert system_content == "Base system prompt."


# ======================================================================
# Integration test — real embedding model + real files
# ======================================================================

@pytest.mark.integration
def test_rag_full_integration():
    """
    Real end-to-end test: loads actual sample files, embeds them,
    queries with Arabic and English questions, verifies relevant results.

    Skipped if sentence-transformers or chromadb not installed, or if
    the sample knowledge base files are missing.
    """
    pytest.importorskip("sentence_transformers")
    pytest.importorskip("chromadb")

    kb_dir = Path(__file__).resolve().parent.parent / "data" / "knowledge_base"
    sample_ar = kb_dir / "sample_ar.txt"
    sample_en = kb_dir / "sample_en.txt"

    if not sample_ar.exists() or not sample_en.exists():
        pytest.skip("Sample knowledge-base files not found")

    from core.rag.retriever import RAGRetriever

    retriever = RAGRetriever()
    retriever.prepare()

    # Use a fresh in-memory-like store for the integration test
    retriever._store.prepare()
    retriever._store.reset()

    n = retriever.ingest_directory(kb_dir)
    assert n > 0, "No chunks ingested"
    assert retriever.store_count > 0

    # --- Arabic query ---
    ar_results = retriever.retrieve("ما هو CyberGuard وكيف يعمل نظام التعرف على الوجوه؟")
    assert len(ar_results) > 0
    ar_texts = " ".join(r["text"] for r in ar_results)
    # Should retrieve content about CyberGuard or face recognition
    assert any(kw in ar_texts for kw in ["CyberGuard", "وجه", "InsightFace", "embedding"]), \
        f"Arabic query returned unrelated content: {ar_texts[:200]}"

    # --- English query ---
    en_results = retriever.retrieve("How does face recognition work in CyberGuard?")
    assert len(en_results) > 0
    en_texts = " ".join(r["text"] for r in en_results)
    assert any(kw in en_texts for kw in ["face", "CyberGuard", "embedding", "InsightFace"]), \
        f"English query returned unrelated content: {en_texts[:200]}"

    # --- Cross-lingual: Arabic query should find English content too ---
    cross_results = retriever.retrieve("تشفير البيانات وحمايتها")
    assert len(cross_results) > 0

    print(f"\n✅ Integration test passed — {n} chunks ingested")
    print(f"   Arabic query top result: {ar_results[0]['text'][:100]}…")
    print(f"   English query top result: {en_results[0]['text'][:100]}…")
