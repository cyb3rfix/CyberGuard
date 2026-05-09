"""Tests for PySide6 UI screens — runs headless using offscreen platform."""

from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

# QApplication must be created once per test session
_app = None


@pytest.fixture(scope="session", autouse=True)
def qt_app():
    global _app
    from PySide6.QtWidgets import QApplication
    _app = QApplication.instance() or QApplication([])
    yield _app


# ===================================================================
# LoginScreen
# ===================================================================

def test_login_screen_import():
    from ui.screens.login_screen import LoginScreen
    assert LoginScreen is not None


def test_login_screen_instantiates():
    from ui.screens.login_screen import LoginScreen
    screen = LoginScreen()
    assert screen is not None


def test_login_screen_has_camera_label():
    from ui.screens.login_screen import LoginScreen
    screen = LoginScreen()
    assert screen._camera_label is not None


def test_login_screen_has_register_button():
    from ui.screens.login_screen import LoginScreen
    screen = LoginScreen()
    assert screen._btn_register is not None


def test_login_screen_set_status_ok():
    from ui.screens.login_screen import LoginScreen
    screen = LoginScreen()
    screen.set_status("مرحباً!", ok=True)
    assert "مرحباً" in screen._status_label.text()


def test_login_screen_emits_show_register(qt_app):
    from ui.screens.login_screen import LoginScreen
    screen = LoginScreen()
    fired = []
    screen.show_register.connect(lambda: fired.append(True))
    screen._btn_register.click()
    assert len(fired) == 1


def test_login_screen_on_face_recognised_emits_login_success(qt_app):
    from ui.screens.login_screen import LoginScreen
    screen = LoginScreen()
    received = []
    screen.login_success.connect(lambda name: received.append(name))
    screen.on_face_recognised("Ali")
    assert len(received) == 1
    assert received[0] == "Ali"


def test_login_screen_skip_with_name(qt_app):
    from ui.screens.login_screen import LoginScreen
    screen = LoginScreen()
    received = []
    screen.login_success.connect(lambda name: received.append(name))
    screen._name_input.setText("Ali")
    screen._btn_skip.click()
    assert received == ["Ali"]


def test_login_screen_skip_without_name_uses_default(qt_app):
    from ui.screens.login_screen import LoginScreen
    screen = LoginScreen()
    received = []
    screen.login_success.connect(lambda name: received.append(name))
    screen._name_input.clear()
    screen._btn_skip.click()
    assert len(received) == 1
    assert received[0] == "مستخدم"


# ===================================================================
# RegisterScreen
# ===================================================================

def test_register_screen_instantiates():
    from ui.screens.register_screen import RegisterScreen
    assert RegisterScreen() is not None


def test_register_screen_has_name_input():
    from ui.screens.register_screen import RegisterScreen
    screen = RegisterScreen()
    assert screen._name_input is not None


def test_register_screen_has_progress_bar():
    from ui.screens.register_screen import RegisterScreen
    screen = RegisterScreen()
    assert screen._progress is not None
    assert screen._progress.maximum() == 5


def test_register_screen_capture_increments_count(qt_app):
    from ui.screens.register_screen import RegisterScreen
    screen = RegisterScreen()
    screen._name_input.setText("Test User")
    screen.on_capture_success()
    assert screen._capture_count == 1
    assert screen._progress.value() == 1


def test_register_screen_five_captures_emits_complete(qt_app):
    from ui.screens.register_screen import RegisterScreen
    screen = RegisterScreen()
    screen._name_input.setText("Alice")
    received = []
    screen.registration_complete.connect(lambda name: received.append(name))
    for _ in range(5):
        screen.on_capture_success()
    assert len(received) == 1
    assert received[0] == "Alice"


def test_register_screen_reset_clears_count():
    from ui.screens.register_screen import RegisterScreen
    screen = RegisterScreen()
    screen._name_input.setText("Test")
    for _ in range(3):
        screen.on_capture_success()
    screen.reset()
    assert screen._capture_count == 0
    assert screen._progress.value() == 0
    assert screen._name_input.text() == ""


def test_register_screen_back_emits_signal(qt_app):
    from ui.screens.register_screen import RegisterScreen
    screen = RegisterScreen()
    fired = []
    screen.back_to_login.connect(lambda: fired.append(True))
    screen._btn_back.click()
    assert len(fired) == 1


# ===================================================================
# ChatScreen
# ===================================================================

def test_chat_screen_instantiates():
    from ui.screens.chat_screen import ChatScreen
    assert ChatScreen() is not None


def test_chat_screen_has_text_input():
    from ui.screens.chat_screen import ChatScreen
    assert ChatScreen()._text_input is not None


def test_chat_screen_add_user_message():
    from ui.screens.chat_screen import ChatScreen
    screen = ChatScreen()
    screen.add_user_message("Hello world")
    assert screen._chat_layout.count() == 1


def test_chat_screen_streaming_accumulates_tokens():
    from ui.screens.chat_screen import ChatScreen
    screen = ChatScreen()
    screen.start_assistant_message()
    for tok in ["Cyber", "Guard", " rocks"]:
        screen.append_token(tok)
    screen.finish_assistant_message()
    bubble = screen._chat_layout.itemAt(0).widget()
    assert bubble.text == "CyberGuard rocks"


def test_chat_screen_set_mode_badge():
    from ui.screens.chat_screen import ChatScreen
    screen = ChatScreen()
    screen.set_mode("offline")
    assert "Offline" in screen._mode_badge.text()
    screen.set_mode("online")
    assert "Online" in screen._mode_badge.text()


def test_chat_screen_set_thinking_disables_input():
    from ui.screens.chat_screen import ChatScreen
    screen = ChatScreen()
    screen.set_thinking(True)
    assert not screen._send_btn.isEnabled()
    screen.set_thinking(False)
    assert screen._send_btn.isEnabled()


def test_chat_screen_send_emits_signal(qt_app):
    from ui.screens.chat_screen import ChatScreen
    screen = ChatScreen()
    received = []
    screen.send_message.connect(lambda text: received.append(text))
    screen._text_input.setText("test message")
    screen._send_btn.click()
    assert len(received) == 1
    assert received[0] == "test message"


def test_chat_screen_clear_chat():
    from ui.screens.chat_screen import ChatScreen
    screen = ChatScreen()
    screen.add_user_message("msg1")
    screen.add_user_message("msg2")
    screen.clear_chat()
    assert screen._chat_layout.count() == 0


# ===================================================================
# SettingsScreen
# ===================================================================

def test_settings_screen_instantiates():
    from ui.screens.settings_screen import SettingsScreen
    assert SettingsScreen() is not None


def test_settings_screen_default_online():
    from ui.screens.settings_screen import SettingsScreen
    screen = SettingsScreen()
    assert screen.selected_mode == "online"


def test_settings_screen_load_settings():
    from ui.screens.settings_screen import SettingsScreen
    screen = SettingsScreen()
    screen.load_settings("offline", "en")
    assert screen.selected_mode == "offline"
    assert screen.selected_language == "en"


def test_settings_screen_save_emits_signal(qt_app):
    from ui.screens.settings_screen import SettingsScreen
    screen = SettingsScreen()
    received = []
    screen.settings_saved.connect(lambda mode, lang: received.append((mode, lang)))
    screen._radio_offline.setChecked(True)
    screen._radio_en.setChecked(True)
    screen._btn_save.click()
    assert len(received) == 1
    assert received[0] == ("offline", "en")


def test_settings_screen_back_emits_signal(qt_app):
    from ui.screens.settings_screen import SettingsScreen
    screen = SettingsScreen()
    fired = []
    screen.back_to_chat.connect(lambda: fired.append(True))
    screen._btn_back.click()
    assert len(fired) == 1


def test_settings_offline_available_shows_ok():
    from ui.screens.settings_screen import SettingsScreen
    screen = SettingsScreen()
    screen.set_offline_available(True)
    assert "✅" in screen._lbl_offline_status.text()
    assert screen._lbl_offline_status.objectName() == "lblStatusOk"


def test_settings_offline_unavailable_shows_warning():
    from ui.screens.settings_screen import SettingsScreen
    screen = SettingsScreen()
    screen.set_offline_available(False)
    assert "⚠️" in screen._lbl_offline_status.text()
    assert "GGUF" in screen._lbl_offline_status.text()


def test_conversation_service_set_llm_mode():
    from core.conversation.conversation_service import ConversationService
    from unittest.mock import MagicMock

    llm = MagicMock()
    llm.is_ready = True
    svc = ConversationService(llm_manager=llm, rag_retriever=MagicMock(is_ready=True))
    svc.set_llm_mode("offline")
    llm.set_mode.assert_called_once_with("offline")


def test_conversation_service_set_llm_mode_no_method():
    from core.conversation.conversation_service import ConversationService
    from unittest.mock import MagicMock
    # LLM without set_mode should not crash
    class SimpleLLM:
        is_ready = True
        def generate(self, messages, stream=True):
            yield "ok"

    svc = ConversationService(llm_manager=SimpleLLM(), rag_retriever=MagicMock(is_ready=True))
    svc.set_llm_mode("offline")  # must not raise


# ===================================================================
# MainWindow
# ===================================================================

def test_main_window_instantiates():
    from ui.main_window import MainWindow
    win = MainWindow()
    assert win is not None
    win.close()


def test_main_window_starts_on_login():
    from ui.main_window import MainWindow
    win = MainWindow()
    current = win._stack.currentWidget()
    assert current is win._login
    win.close()


def test_main_window_show_screen_navigates():
    from ui.main_window import MainWindow
    win = MainWindow()
    win.show_screen(MainWindow.SCREEN_CHAT)
    assert win._stack.currentWidget() is win._chat
    win.close()


def test_main_window_login_success_switches_to_conversations(qt_app):
    from ui.main_window import MainWindow
    win = MainWindow()
    win._login.login_success.emit("Bob")
    assert win._stack.currentWidget() is win._conversations
    assert win.current_user == "Bob"
    win.close()


def test_main_window_show_register_navigates():
    from ui.main_window import MainWindow
    win = MainWindow()
    win._login.show_register.emit()
    assert win._stack.currentWidget() is win._register
    win.close()


def test_main_window_back_from_register_returns_login():
    from ui.main_window import MainWindow
    win = MainWindow()
    win.show_screen(MainWindow.SCREEN_REGISTER)
    win._register.back_to_login.emit()
    assert win._stack.currentWidget() is win._login
    win.close()
