"""ConversationService: stateful chat loop combining RAG retrieval and LLM generation."""

from __future__ import annotations

from typing import TYPE_CHECKING, Generator, List, Optional

from config import settings
from config.prompts import t
from utils.logger import logger
from utils.text_utils import detect_language

if TYPE_CHECKING:
    from core.llm.llm_manager import LLMManager
    from core.rag.retriever import RAGRetriever
    from core.storage.conversation_repository import ConversationRepository

# Keywords that trigger greeting/identity responses in docs-only mode.
_GREETINGS = frozenset({
    # Arabic
    "مرحب", "أهل", "السلام عليك", "صباح", "مساء", "شكر", "من أنت",
    "ما اسمك", "عرّف", "عرفني",
    # English
    "hello", "hi", "hey", "good morning", "good evening",
    "who are you", "what are you", "thanks", "thank you", "introduce",
})

_DOCS_ONLY_THRESHOLD = 0.6   # cosine distance above which a chunk is "not relevant"


def _is_greeting_or_identity(text: str) -> bool:
    """Return True if the text is a greeting or identity question."""
    lower = text.lower().strip()
    return any(kw in lower for kw in _GREETINGS)


class ConversationService:
    """Manages a stateful bilingual chat session.

    Responsibilities:
    - Detect query language (Arabic / English)
    - Retrieve relevant context via RAGRetriever
    - Build an augmented prompt: system + history + current query
    - Stream tokens from LLMManager
    - Maintain turn-by-turn history, trimmed to max_history pairs
    - Optionally persist messages to SQLite via ConversationRepository
    """

    def __init__(
        self,
        llm_manager: Optional["LLMManager"] = None,
        rag_retriever: Optional["RAGRetriever"] = None,
        max_history: int = settings.MAX_HISTORY_TURNS,
        base_system_prompt: Optional[str] = None,
        conversation_id: Optional[int] = None,
        repository: Optional["ConversationRepository"] = None,
    ) -> None:
        self._llm = llm_manager
        self._rag = rag_retriever
        self._max_history = max_history
        self._base_system_prompt = base_system_prompt
        self._history: List[dict] = []
        self._conversation_id = conversation_id
        self._repository = repository
        self._docs_only: bool = False

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def prepare(self) -> None:
        """Initialise LLM and RAG subsystems if not already provided."""
        if self._llm is None:
            from core.llm.llm_manager import LLMManager
            self._llm = LLMManager()

        if self._rag is None:
            from core.rag.retriever import RAGRetriever
            self._rag = RAGRetriever()

        if not self._llm.is_ready:
            self._llm.prepare()

        if not self._rag.is_ready:
            self._rag.prepare()

        logger.info("ConversationService ready")

    @property
    def is_ready(self) -> bool:
        return (
            self._llm is not None
            and self._rag is not None
            and self._llm.is_ready
            and self._rag.is_ready
        )

    # ------------------------------------------------------------------ #
    # History
    # ------------------------------------------------------------------ #

    @property
    def history(self) -> List[dict]:
        """Return a shallow copy of the conversation history."""
        return list(self._history)

    def clear_history(self) -> None:
        """Discard all previous turns."""
        self._history = []
        logger.debug("Conversation history cleared")

    def set_conversation(
        self,
        conversation_id: int,
        repository: "ConversationRepository",
        history: Optional[List[dict]] = None,
    ) -> None:
        """Switch to a conversation (new or existing) for DB persistence.

        Args:
            conversation_id: The DB primary key of the active conversation.
            repository: Repository used to persist messages.
            history: Pre-loaded message history for a resumed conversation.
        """
        self._conversation_id = conversation_id
        self._repository = repository
        self._history = list(history) if history else []
        logger.debug(f"ConversationService: switched to conversation id={conversation_id}")

    def set_docs_only(self, enabled: bool) -> None:
        """Toggle docs-only mode. When enabled, answers are restricted to
        documents attached to the current conversation."""
        self._docs_only = enabled
        logger.info(f"ConversationService: docs_only={'on' if enabled else 'off'}")

    def set_llm_mode(self, mode: str) -> None:
        """Propagate mode switch ('online'/'offline') to the LLM backend."""
        if self._llm is not None and hasattr(self._llm, "set_mode"):
            self._llm.set_mode(mode)
            logger.info(f"ConversationService: LLM mode → {mode}")

    @property
    def docs_only(self) -> bool:
        return self._docs_only

    # ------------------------------------------------------------------ #
    # Chat
    # ------------------------------------------------------------------ #

    def chat(
        self,
        query: str,
        stream: bool = True,
    ) -> Generator[str, None, None]:
        """Send a query and yield streamed response tokens.

        The full turn (user + assistant) is appended to history after
        all tokens have been yielded.

        Args:
            query: User's input (Arabic or English).
            stream: Whether to yield tokens one at a time.

        Yields:
            str: Individual token strings from the LLM.
        """
        if not self.is_ready:
            raise RuntimeError("ConversationService: call prepare() before chat()")

        lang = detect_language(query)

        if self._docs_only:
            yield from self._chat_docs_only(query, lang, stream)
        else:
            yield from self._chat_normal(query, lang, stream)

    # ------------------------------------------------------------------ #
    # Internal chat implementations
    # ------------------------------------------------------------------ #

    def _chat_normal(
        self,
        query: str,
        lang: str,
        stream: bool,
    ) -> Generator[str, None, None]:
        """Standard RAG chat — uses global knowledge base."""
        base_prompt = self._base_system_prompt or t("system_prompt", lang)
        rag_messages = self._rag.build_rag_prompt(query, base_prompt)
        system_msg = rag_messages[0]
        user_msg = rag_messages[-1]

        recent_history = self._history[-(self._max_history * 2):]
        messages = [system_msg] + recent_history + [user_msg]

        full_response: List[str] = []
        for token in self._llm.generate(messages, stream=stream):
            full_response.append(token)
            yield token

        self._commit_turn(query, "".join(full_response))

    def _chat_docs_only(
        self,
        query: str,
        lang: str,
        stream: bool,
    ) -> Generator[str, None, None]:
        """Docs-only chat — answers restricted to per-conversation VectorStore."""
        # 1. Greetings / identity questions always get a direct response
        if _is_greeting_or_identity(query):
            reply = t("docs_only_greeting", lang)
            yield reply
            self._commit_turn(query, reply)
            return

        # 2. Retrieve from per-conversation VectorStore; fall back to global KB if empty
        chunks: List[dict] = []
        query_emb = self._rag.embedding_service.encode_query(query)
        try:
            from core.rag.vector_store import VectorStore

            if self._conversation_id is not None:
                conv_store = VectorStore.for_conversation(self._conversation_id)
                conv_store.prepare()
                logger.debug(
                    f"ConversationService docs_only: conv_{self._conversation_id} "
                    f"has {conv_store.count} chunk(s)"
                )
                if conv_store.count > 0:
                    chunks = conv_store.query(query_emb, top_k=4)

            # Fallback: if conversation has no attached files, use global KB
            if not chunks and self._rag is not None:
                logger.debug("ConversationService docs_only: falling back to global KB")
                chunks = self._rag._store.query(query_emb, top_k=4)

        except Exception as exc:
            logger.warning(f"ConversationService: docs_only retrieval failed — {exc}")

        # 3. Filter by relevance threshold
        relevant = [c for c in chunks if c.get("distance", 1.0) <= _DOCS_ONLY_THRESHOLD]

        if not relevant:
            reply = t("docs_only_no_context", lang)
            yield reply
            self._commit_turn(query, reply)
            return

        # 4. Build context-injected system prompt and call LLM
        context_parts = []
        for r in relevant:
            src = r["metadata"].get("source", "doc")
            context_parts.append(f"[{src}]\n{r['text']}")
        context_block = "\n\n---\n\n".join(context_parts)

        base_prompt = t("docs_only_system_prompt", lang)
        if lang == "ar":
            context_header = "محتوى الوثائق المرفقة:\n\n"
        else:
            context_header = "Attached document content:\n\n"
        system_content = f"{base_prompt}\n\n{context_header}{context_block}"

        system_msg = {"role": "system", "content": system_content}
        user_msg = {"role": "user", "content": query}
        recent_history = self._history[-(self._max_history * 2):]
        messages = [system_msg] + recent_history + [user_msg]

        full_response: List[str] = []
        for token in self._llm.generate(messages, stream=stream):
            full_response.append(token)
            yield token

        self._commit_turn(query, "".join(full_response))

    def _commit_turn(self, query: str, assistant_reply: str) -> None:
        """Append turn to history and persist to DB."""
        self._history.append({"role": "user", "content": query})
        self._history.append({"role": "assistant", "content": assistant_reply})

        if len(self._history) > self._max_history * 2:
            self._history = self._history[-(self._max_history * 2):]

        if self._repository is not None and self._conversation_id is not None:
            try:
                self._repository.add_message(self._conversation_id, "user", query)
                self._repository.add_message(self._conversation_id, "assistant", assistant_reply)
                if len(self._history) == 2:
                    self._repository.update_title(self._conversation_id, query[:50])
            except Exception as exc:
                logger.warning(f"ConversationService: DB save failed — {exc}")
