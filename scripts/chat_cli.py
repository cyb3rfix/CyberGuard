#!/usr/bin/env python3
"""Interactive text CLI for end-to-end testing of ConversationService.

Usage:
    python scripts/chat_cli.py [--mode offline|online] [--lang ar|en]

Type your question and press Enter. Type 'quit' or 'exit' to stop.
Type '/clear' to reset conversation history.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import os
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

from config import settings
from core.conversation.conversation_service import ConversationService
from utils.logger import logger


def main() -> None:
    parser = argparse.ArgumentParser(description="CyberGuard text chat CLI")
    parser.add_argument("--mode", choices=["offline", "online"], default="online")
    parser.add_argument("--lang", choices=["ar", "en"], default="ar")
    args = parser.parse_args()

    print(f"\n{'='*60}")
    print("  CyberGuard Assistant — Text CLI")
    print(f"  Mode: {args.mode}  |  Default lang: {args.lang}")
    print(f"  Type 'quit' to exit, '/clear' to reset history")
    print(f"{'='*60}\n")

    svc = ConversationService()

    print("Preparing services (loading models)…")
    try:
        svc._llm = _build_llm(args.mode)
        svc._rag = _build_rag()
        svc.prepare()
    except Exception as exc:
        print(f"[ERROR] Failed to prepare: {exc}")
        sys.exit(1)

    print("Ready!\n")

    while True:
        try:
            query = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if not query:
            continue
        if query.lower() in ("quit", "exit"):
            print("Bye!")
            break
        if query == "/clear":
            svc.clear_history()
            print("[History cleared]\n")
            continue

        print("Assistant: ", end="", flush=True)
        try:
            for token in svc.chat(query):
                print(token, end="", flush=True)
        except Exception as exc:
            print(f"\n[ERROR] {exc}")
        print("\n")


def _build_llm(mode: str):
    from core.llm.llm_manager import LLMManager
    mgr = LLMManager()
    mgr.set_mode(mode, persist=False)
    mgr.prepare()
    return mgr


def _build_rag():
    from core.rag.retriever import RAGRetriever
    rag = RAGRetriever()
    rag.prepare()
    kb_dir = settings.BASE_DIR / "data" / "knowledge_base"
    if kb_dir.exists():
        n = rag.ingest_directory(kb_dir)
        print(f"  RAG: {n} new chunks ingested ({rag.store_count} total)")
    return rag


if __name__ == "__main__":
    main()
