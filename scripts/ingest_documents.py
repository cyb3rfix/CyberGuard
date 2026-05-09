#!/usr/bin/env python3
"""Ingest all documents in data/knowledge_base/ into the vector store.

Usage:
    python scripts/ingest_documents.py [--reset] [--dir PATH]

Options:
    --reset     Clear the existing collection before ingesting.
    --dir PATH  Path to knowledge base directory (default: data/knowledge_base/).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure project root is on sys.path when run directly
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings
from core.rag.retriever import RAGRetriever
from utils.logger import logger


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest documents into CyberGuard RAG.")
    parser.add_argument("--reset", action="store_true", help="Reset the vector store first.")
    parser.add_argument(
        "--dir",
        type=Path,
        default=settings.BASE_DIR / "data" / "knowledge_base",
        help="Path to knowledge base directory.",
    )
    args = parser.parse_args()

    kb_dir: Path = args.dir
    if not kb_dir.exists():
        logger.error(f"Knowledge base directory not found: {kb_dir}")
        sys.exit(1)

    logger.info(f"Starting ingestion from {kb_dir} (reset={args.reset})")

    retriever = RAGRetriever()
    retriever.prepare()

    total = retriever.ingest_directory(kb_dir, replace_all=args.reset)

    logger.info(f"Ingestion complete — {total} chunks stored (total in DB: {retriever.store_count})")
    print(f"\n✅ Ingested {total} chunks. Total in vector DB: {retriever.store_count}")


if __name__ == "__main__":
    main()
