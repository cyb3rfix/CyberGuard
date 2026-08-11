"""MainWindow — QStackedWidget host for all four screens."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMainWindow, QStackedWidget, QWidget

from config import settings
from utils.logger import logger


class MainWindow(QMainWindow):
    """Application shell: hosts Login, Register, Chat, and Settings screens
    inside a QStackedWidget and routes navigation signals between them.
    """

    SCREEN_LOGIN = "login"
    SCREEN_REGISTER = "register"
    SCREEN_CONVERSATIONS = "conversations"
    SCREEN_CHAT = "chat"
    SCREEN_SETTINGS = "settings"
    SCREEN_KB = "knowledge_base"

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._current_user: str = ""

        # Workers — injected after construction via set_* methods
        self._face_worker = None
        self._voice_worker = None
        self._tts_worker = None
        self._chat_service = None
        self._rag_retriever = None
        self._collected_embeddings: list = []
        self._current_conversation_id: Optional[int] = None

        # Conversation persistence — created lazily on first use
        self._repo = None

        self._setup_window()
        self._build_screens()
        self._connect_signals()
        self._apply_stylesheet()

        self.show_screen(self.SCREEN_LOGIN)

    # ------------------------------------------------------------------ #
    # Setup
    # ------------------------------------------------------------------ #

    def _setup_window(self) -> None:
        w, h = settings.WINDOW_SIZE
        self.setWindowTitle("CyberGuard Assistant")
        self.setMinimumSize(w, h)
        self.resize(w, h)

        self._stack = QStackedWidget()
        self.setCentralWidget(self._stack)

    def _build_screens(self) -> None:
        from ui.screens.chat_screen import ChatScreen
        from ui.screens.conversation_list_screen import ConversationListScreen
        from ui.screens.knowledge_base_screen import KnowledgeBaseScreen
        from ui.screens.login_screen import LoginScreen
        from ui.screens.register_screen import RegisterScreen
        from ui.screens.settings_screen import SettingsScreen

        self._login = LoginScreen()
        self._register = RegisterScreen()
        self._conversations = ConversationListScreen()
        self._chat = ChatScreen()
        self._settings = SettingsScreen()
        self._kb = KnowledgeBaseScreen()

        self._screens: dict[str, QWidget] = {
            self.SCREEN_LOGIN: self._login,
            self.SCREEN_REGISTER: self._register,
            self.SCREEN_CONVERSATIONS: self._conversations,
            self.SCREEN_CHAT: self._chat,
            self.SCREEN_SETTINGS: self._settings,
            self.SCREEN_KB: self._kb,
        }

        for screen in self._screens.values():
            self._stack.addWidget(screen)

    def _connect_signals(self) -> None:
        # Login → ConversationList / Register
        self._login.login_success.connect(self._on_login_success)
        self._login.show_register.connect(lambda: self.show_screen(self.SCREEN_REGISTER))

        # Register → Login
        self._register.back_to_login.connect(lambda: self.show_screen(self.SCREEN_LOGIN))
        self._register.registration_complete.connect(self._on_registration_complete)

        # ConversationList → Chat (new or existing) / Logout
        self._conversations.new_conversation.connect(self._on_new_conversation)
        self._conversations.open_conversation.connect(self._on_open_conversation)
        self._conversations.logout_requested.connect(self._on_logout)

        # Chat → Settings / Logout / File analysis / Docs-only toggle
        self._chat.show_settings.connect(self._on_show_settings)
        self._chat.logout_requested.connect(self._on_logout)
        self._chat.analyze_files_requested.connect(self._on_analyze_files)
        self._chat.docs_only_toggled.connect(self._on_docs_only_toggled)

        # Settings → Chat / Logout / KB
        self._settings.back_to_chat.connect(lambda: self.show_screen(self.SCREEN_CHAT))
        self._settings.settings_saved.connect(self._on_settings_saved)
        self._settings.logout_requested.connect(self._on_logout)
        self._settings.show_kb.connect(self._on_show_kb)

        # KB → Settings
        self._kb.back_requested.connect(lambda: self.show_screen(self.SCREEN_SETTINGS))
        self._kb.add_requested.connect(self._on_kb_add)
        self._kb.delete_requested.connect(self._on_kb_delete)

    def _apply_stylesheet(self) -> None:
        qss_path = Path(__file__).parent / "style.qss"
        if qss_path.exists():
            self.setStyleSheet(qss_path.read_text(encoding="utf-8"))

    # ------------------------------------------------------------------ #
    # Navigation
    # ------------------------------------------------------------------ #

    def show_screen(self, name: str) -> None:
        """Switch the visible screen by name, updating face worker mode."""
        screen = self._screens.get(name)
        if screen is None:
            logger.warning(f"MainWindow: unknown screen '{name}'")
            return
        self._stack.setCurrentWidget(screen)

        if self._face_worker is not None:
            from ui.workers.face_worker import FaceWorker

            if name == self.SCREEN_LOGIN:
                self._face_worker.set_mode(FaceWorker.MODE_LOGIN)
                if not self._face_worker.isRunning():
                    self._face_worker.start()
                self._face_worker.resume()
            elif name == self.SCREEN_REGISTER:
                self._collected_embeddings = []
                self._face_worker.set_mode(FaceWorker.MODE_REGISTER)
                if not self._face_worker.isRunning():
                    self._face_worker.start()
                self._face_worker.resume()
            else:
                # Camera not needed on Chat/Settings/KB/Conversations screens
                self._face_worker.suspend()

        logger.debug(f"MainWindow: showing screen '{name}'")

    # ------------------------------------------------------------------ #
    # Signal handlers
    # ------------------------------------------------------------------ #

    def _on_login_success(self, name: str) -> None:
        self._current_user = name
        self._ensure_repo()
        self._conversations.load_user(name, self._repo)
        self.show_screen(self.SCREEN_CONVERSATIONS)
        logger.info(f"MainWindow: logged in as '{name}'")

    def _ensure_repo(self) -> None:
        """Create the ConversationRepository on first use."""
        if self._repo is None:
            from core.storage.conversation_repository import ConversationRepository
            self._repo = ConversationRepository()

    def _on_new_conversation(self, user_face_id: str) -> None:
        """Create a fresh conversation in the DB and open an empty ChatScreen."""
        from config import settings as cfg
        self._ensure_repo()
        conv_id = self._repo.create_conversation(
            user_face_id,
            language=cfg.DEFAULT_LANGUAGE,
            mode=cfg.LLM_MODE,
        )
        self._current_conversation_id = conv_id
        if self._chat_service is not None:
            self._chat_service.set_conversation(conv_id, self._repo)
        self._chat.set_user_name(self._current_user)
        self._chat.clear_chat()
        self.show_screen(self.SCREEN_CHAT)
        logger.info(f"MainWindow: new conversation id={conv_id} for '{user_face_id}'")

    def _on_open_conversation(self, conversation_id: int) -> None:
        """Load an existing conversation from the DB and open ChatScreen."""
        self._ensure_repo()
        self._current_conversation_id = conversation_id
        messages = self._repo.get_messages(conversation_id)
        history = [{"role": m.role, "content": m.content} for m in messages]
        if self._chat_service is not None:
            self._chat_service.set_conversation(conversation_id, self._repo, history=history)
        self._chat.set_user_name(self._current_user)
        self._chat.load_conversation(history)
        self.show_screen(self.SCREEN_CHAT)
        logger.info(f"MainWindow: opened conversation id={conversation_id}")

    def _on_logout(self) -> None:
        """Clear session state and return to Login screen."""
        from PySide6.QtWidgets import QMessageBox
        from config.prompts import t
        box = QMessageBox(self)
        box.setWindowTitle(t("logout_confirm_title"))
        box.setText(t("logout_confirm_message"))
        yes_btn = box.addButton(t("logout_yes"), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(t("logout_no"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is not yes_btn:
            return
        self._current_user = ""
        self._current_conversation_id = None
        if self._chat_service is not None:
            self._chat_service.clear_history()
            self._chat_service._conversation_id = None
            self._chat_service._repository = None
        self._chat.clear_chat()
        self.show_screen(self.SCREEN_LOGIN)
        logger.info("MainWindow: user logged out")

    def _on_registration_complete(self, name: str) -> None:
        if self._face_worker is not None and self._collected_embeddings:
            try:
                self._face_worker.save_face(name, self._collected_embeddings)
            except Exception as exc:
                logger.warning(f"MainWindow: could not save face for '{name}': {exc}")
        self._collected_embeddings = []
        logger.info(f"MainWindow: registered new user '{name}'")
        self.show_screen(self.SCREEN_LOGIN)

    def _on_show_settings(self) -> None:
        # Read mode from the live LLMManager instead of creating a new instance
        mode = settings.LLM_MODE
        if self._chat_service is not None and hasattr(self._chat_service, "_llm") \
                and self._chat_service._llm is not None:
            mode = getattr(self._chat_service._llm, "mode", mode)

        # Tell the settings screen whether an offline model is available
        offline_available = False
        try:
            from config import settings as cfg
            offline_available = cfg.OFFLINE_LLM_PATH.exists()
        except Exception:
            pass

        self._settings.load_settings(mode, settings.DEFAULT_LANGUAGE)
        self._settings.set_offline_available(offline_available)
        self.show_screen(self.SCREEN_SETTINGS)

    def _on_settings_saved(self, mode: str, language: str) -> None:
        self._chat.set_mode(mode)
        if self._voice_worker is not None:
            self._voice_worker._language = language
        # Propagate mode to the live LLM backend
        if self._chat_service is not None:
            self._chat_service.set_llm_mode(mode)
        logger.info(f"MainWindow: settings saved — mode={mode}, lang={language}")
        self.show_screen(self.SCREEN_CHAT)

    def _on_send_message(self, text: str) -> None:
        """Spawn a per-message ChatWorker and wire it to the chat screen."""
        if self._chat_service is None:
            return
        from ui.workers.chat_worker import ChatWorker

        self._chat.add_user_message(text)
        self._chat.set_thinking(True)
        self._chat.start_assistant_message()

        # Accumulate tokens so TTS receives the full response.
        accumulated: list[str] = []

        # parent=self keeps the C++ QThread alive until Qt's deleteLater
        # processes it.  Without a parent and no other Python reference,
        # the GC can collect the worker object while the OS thread still runs.
        worker = ChatWorker(self._chat_service, text, parent=self)
        worker.token_ready.connect(self._chat.append_token)
        worker.token_ready.connect(lambda t: accumulated.append(t))
        worker.done.connect(self._chat.finish_assistant_message)
        worker.done.connect(lambda: self._chat.set_thinking(False))
        worker.done.connect(lambda: self._speak("".join(accumulated)))
        # Use QThread's built-in finished (fires after run() fully returns
        # and the OS thread is done) — not our custom 'done' which fires
        # from inside run() while the thread is still technically alive.
        worker.finished.connect(worker.deleteLater)
        worker.error.connect(self._on_chat_error)
        worker.start()

    def _on_voice_transcription(self, text: str) -> None:
        self._on_send_message(text)

    def _speak(self, text: str) -> None:
        if self._tts_worker is not None and text.strip():
            self._tts_worker.speak(text)

    def _on_chat_error(self, msg: str) -> None:
        self._chat.set_thinking(False)
        self._chat.show_error(f"خطأ: {msg}")
        logger.warning(f"MainWindow: chat error — {msg}")

    def _on_show_kb(self) -> None:
        from config import settings as cfg
        self._kb.load_files(cfg.DATA_DIR / "knowledge_base")
        self.show_screen(self.SCREEN_KB)

    def _on_kb_add(self, path: str) -> None:
        if self._rag_retriever is None:
            self._kb.show_status("نموذج الـ embedding غير جاهز", ok=False)
            return
        from config import settings as cfg
        from ui.workers.kb_ingest_worker import KBIngestWorker

        src = Path(path)
        kb_dir = cfg.DATA_DIR / "knowledge_base"
        self._kb.set_busy(True)
        self._kb.show_status("⏳  جارٍ التحليل…", ok=True)

        worker = KBIngestWorker(src, kb_dir, self._rag_retriever, parent=self)
        worker.done.connect(lambda n: self._on_kb_add_done(n, kb_dir))
        worker.error.connect(lambda msg: self._on_kb_error(msg))
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _on_kb_add_done(self, chunks: int, kb_dir) -> None:
        self._kb.set_busy(False)
        self._kb.show_status(f"✅  تمت الإضافة ({chunks} مقطع)", ok=True)
        self._kb.load_files(kb_dir)

    def _on_kb_error(self, msg: str) -> None:
        self._kb.set_busy(False)
        self._kb.show_status(f"خطأ: {msg}", ok=False)
        logger.warning(f"MainWindow: KB error — {msg}")

    def _on_kb_delete(self, filename: str) -> None:
        from config import settings as cfg
        kb_dir = cfg.DATA_DIR / "knowledge_base"
        target = kb_dir / filename
        try:
            if self._rag_retriever is not None:
                self._rag_retriever._store.delete_source(filename)
            if target.exists():
                target.unlink()
            self._kb.show_status(f"🗑  تم حذف «{filename}»", ok=True)
            self._kb.load_files(kb_dir)
            logger.info(f"MainWindow: deleted KB file '{filename}'")
        except Exception as exc:
            self._kb.show_status(f"خطأ في الحذف: {exc}", ok=False)
            logger.warning(f"MainWindow: KB delete error — {exc}")

    def _on_docs_only_toggled(self, enabled: bool) -> None:
        if self._chat_service is not None:
            self._chat_service.set_docs_only(enabled)
            logger.info(f"MainWindow: docs_only={'on' if enabled else 'off'}")

    def _on_analyze_files(self, paths: list) -> None:
        """Spawn a DocumentIngestWorker for the attached files."""
        if self._rag_retriever is None or self._current_conversation_id is None:
            self._chat.show_error("لا يمكن تحليل الملفات — المحادثة أو نموذج الـ embedding غير جاهز")
            return
        from ui.workers.document_ingest_worker import DocumentIngestWorker

        worker = DocumentIngestWorker(
            paths=paths,
            conversation_id=self._current_conversation_id,
            embedding_service=self._rag_retriever.embedding_service,
            parent=self,
        )
        self._chat.set_ingest_progress(0, len(paths))
        worker.progress.connect(self._chat.set_ingest_progress)
        worker.done.connect(self._chat.finish_ingest)
        worker.done.connect(worker.deleteLater)
        worker.error.connect(lambda msg: self._chat.show_error(f"خطأ في التحليل: {msg}"))
        worker.error.connect(lambda: self._chat._ingest_progress.hide())
        worker.start()
        logger.info(f"MainWindow: ingesting {len(paths)} file(s) for conv={self._current_conversation_id}")

    def _on_embedding_ready(self, embedding) -> None:
        self._collected_embeddings.append(embedding)
        self._register.on_capture_success()

    def _on_capture_failed(self) -> None:
        self._register.on_capture_failed("لم يُكشف وجه")

    # ------------------------------------------------------------------ #
    # Worker injection API
    # ------------------------------------------------------------------ #

    def set_face_worker(self, worker) -> None:
        """Attach a FaceWorker and open the camera if Login screen is active."""
        self._face_worker = worker
        # App always starts on Login — open camera immediately
        worker.resume()
        worker.frame_ready.connect(self._login.update_frame)
        worker.frame_ready.connect(self._register.update_frame)
        worker.face_recognised.connect(
            lambda name, sim: self._login.on_face_recognised(name)
        )
        worker.embedding_ready.connect(self._on_embedding_ready)
        worker.capture_failed.connect(self._on_capture_failed)
        self._register.capture_requested.connect(worker.request_capture)

    def set_voice_worker(self, worker) -> None:
        """Attach a VoiceWorker. Call before show()."""
        self._voice_worker = worker
        self._chat.voice_pressed.connect(worker.start_capture)
        self._chat.voice_released.connect(worker.stop_capture)
        worker.recording_started.connect(lambda: self._chat.set_voice_listening(True))
        worker.recording_stopped.connect(lambda: self._chat.set_voice_listening(False))
        worker.transcription_ready.connect(self._on_voice_transcription)
        worker.no_speech_detected.connect(
            lambda: self._chat.show_error("لم أفهم كلامك — تحدّث بصوت أوضح أو لفترة أطول  |  Speech unclear — try speaking louder or longer")
        )
        worker.error.connect(lambda msg: self._chat.show_error(f"STT: {msg}"))

    def set_tts_worker(self, worker) -> None:
        """Attach a TTSWorker. Voice output fires automatically after each reply.

        Disables the PTT button while TTS is speaking to prevent acoustic
        feedback (mic picking up speaker output and triggering a second query).
        """
        self._tts_worker = worker
        worker.speech_started.connect(lambda: self._chat.set_voice_enabled(False))
        worker.speech_finished.connect(lambda: self._chat.set_voice_enabled(True))

    def set_conversation_service(self, service) -> None:
        """Attach a ConversationService. Enables chat message handling."""
        self._chat_service = service
        self._chat.send_message.connect(self._on_send_message)

    def set_rag_retriever(self, retriever) -> None:
        """Attach a RAGRetriever so file analysis can use its embedding service."""
        self._rag_retriever = retriever

    # ------------------------------------------------------------------ #
    # Accessors (for workers / tests)
    # ------------------------------------------------------------------ #

    @property
    def login_screen(self):
        return self._login

    @property
    def register_screen(self):
        return self._register

    @property
    def chat_screen(self):
        return self._chat

    @property
    def settings_screen(self):
        return self._settings

    @property
    def current_user(self) -> str:
        return self._current_user
