#!/usr/bin/env python3
"""CyberGuard Assistant — application entry point."""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("HF_DATASETS_OFFLINE", "1")
os.environ.setdefault("QT_LOGGING_RULES", "qt.qpa.theme*=false")   # suppress dbus theme noise

from PySide6.QtWidgets import QApplication

from config import settings
from ui.main_window import MainWindow
from utils.logger import logger


# ------------------------------------------------------------------ #
# Service bootstrap
# ------------------------------------------------------------------ #

def _build_llm():
    from core.llm.llm_manager import LLMManager
    return LLMManager()


def _build_stt():
    from core.stt.stt_manager import STTManager
    stt = STTManager(mode=settings.LLM_MODE)
    try:
        stt.prepare()
    except Exception as exc:
        logger.warning(f"STT prepare failed: {exc}")
    return stt


def _build_tts():
    from core.tts.piper_tts import PiperTTS
    return PiperTTS()


def _build_audio():
    try:
        from services.audio_service import AudioService
        return AudioService()
    except Exception as exc:
        logger.warning(f"AudioService unavailable: {exc}")
        return None


def _build_camera():
    try:
        from services.camera_service import create_camera_service
        return create_camera_service()
        # Camera is opened lazily by FaceWorker.resume() when Login screen activates
    except Exception as exc:
        logger.warning(f"Camera unavailable: {exc}")
        return None


def _build_face_services():
    try:
        from core.face.face_database import FaceDatabase
        from core.face.face_detector import FaceDetector
        from core.face.face_recognizer import FaceRecognizer

        detector = FaceDetector()
        detector.prepare()
        return detector, FaceRecognizer(), FaceDatabase()
    except Exception as exc:
        logger.warning(f"Face services unavailable: {exc}")
        return None, None, None


def _build_rag():
    try:
        from core.rag.retriever import RAGRetriever
        rag = RAGRetriever()
        rag.prepare()
        return rag
    except Exception as exc:
        logger.warning(f"RAG unavailable: {exc}")
        return None


def _build_conversation(llm, rag):
    from core.conversation.conversation_service import ConversationService
    svc = ConversationService(llm_manager=llm, rag_retriever=rag)
    try:
        svc.prepare()
    except Exception as exc:
        logger.warning(f"ConversationService.prepare() failed: {exc}")
    return svc


# ------------------------------------------------------------------ #
# Worker bootstrap
# ------------------------------------------------------------------ #

def _build_face_worker(camera, detector, recognizer, database):
    from ui.workers.face_worker import FaceWorker
    return FaceWorker(camera, detector, recognizer, database)


def _build_voice_worker(audio, stt):
    from ui.workers.voice_worker import VoiceWorker
    return VoiceWorker(audio, stt, language=settings.DEFAULT_LANGUAGE)


def _build_tts_worker(tts, audio):
    from ui.workers.tts_worker import TTSWorker
    return TTSWorker(tts, audio)


# ------------------------------------------------------------------ #
# Entry point
# ------------------------------------------------------------------ #

def main() -> int:
    logger.info("CyberGuard Assistant starting…")

    app = QApplication(sys.argv)
    app.setApplicationName("CyberGuard Assistant")
    app.setOrganizationName("CyberGuard")

    # --- Services ---
    logger.info("Initialising services…")
    llm = _build_llm()
    stt = _build_stt()
    tts = _build_tts()
    audio = _build_audio()
    camera = _build_camera()
    detector, recognizer, face_db = _build_face_services()
    rag = _build_rag()
    conversation = _build_conversation(llm, rag)

    # --- MainWindow ---
    window = MainWindow()

    # --- Wire workers ---
    window.set_conversation_service(conversation)
    if rag is not None:
        window.set_rag_retriever(rag)

    # TTSWorker always starts — uses AudioService when available, spd-say otherwise
    tts_worker = _build_tts_worker(tts, audio)
    tts_worker.start()
    window.set_tts_worker(tts_worker)

    if audio is not None:
        voice_worker = _build_voice_worker(audio, stt)
        voice_worker.start()
        window.set_voice_worker(voice_worker)

    if camera is not None and detector is not None:
        face_worker = _build_face_worker(camera, detector, recognizer, face_db)
        face_worker.start()          # thread starts paused (_active=False)
        try:
            window.set_face_worker(face_worker)   # opens camera for Login screen
        except Exception as exc:
            # Camera hardware missing/unavailable — keep app usable via the
            # Login screen's "skip" fallback instead of crashing at startup.
            logger.warning(f"Face worker setup failed (camera unavailable): {exc}")
            face_worker.stop()
            face_worker.wait(1000)
            try:
                window.login_screen.set_status(
                    "الكاميرا غير متوفرة — استخدم الدخول المباشر  |  Camera unavailable — use direct login",
                    ok=False,
                )
            except Exception:
                pass

    window.showMaximized()

    exit_code = app.exec()

    # --- Graceful shutdown ---
    logger.info("Shutting down workers…")
    for attr in ("_face_worker", "_voice_worker", "_tts_worker"):
        worker = getattr(window, attr, None)
        if worker is not None and worker.isRunning():
            worker.stop()
            worker.wait(3000)

    if camera is not None:
        try:
            camera.close()
        except Exception:
            pass

    logger.info(f"CyberGuard Assistant exited (code={exit_code})")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
